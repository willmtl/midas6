#!/usr/bin/env python3
"""BLUE-CHIP DIP-BUY stock study — does buying a quality large-cap after a sharp drop beat SPY?
This is the lead that fell out of wheel_shock ([[bluechip-dip-premium]]): the option overlay was
killing a real stock signal. Candles-only, so FULL history (not the 2022-10 OPRA era).

Universe: mega+large cap (>=$10B) AND profitable (current Fundamental snapshot — SURVIVORSHIP caveat).
Trigger: single-day close-to-close drop <= -X% (X in 5,10). Buy at the dip day's CLOSE.
Measure vs SPY over the SAME dates (excess strips market beta) at H in {21,63,126} trading days.
Two views: (1) per-trade excess-vs-SPY + t-stat, segmented by threshold/H/half/year/cap/sector;
(2) a continuously-invested overlapping EW BOOK vs SPY (CAGR/Sharpe/maxDD), gross + simple cost.
Persists BacktestResult[bluechip_dip_stock].
Run:  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/bluechip_dip_stock.py [--limit N]
"""
import os, sys, json, datetime as dt
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from pathlib import Path
from collections import defaultdict
from seq_fundamental_study import load_candles
from core.models import Fundamental

DROPS = (-0.05, -0.10)
HS = (21, 63, 126)                 # ~1 / 3 / 6 months in trading days
COST_BPS = 10                      # round-trip cost estimate for the book


def blue_chips():
    out = []
    for tk in (Fundamental.objects.filter(market_cap__gte=10e9, profit_margin__gt=0)
               .values_list("ticker", flat=True).distinct()):
        out.append(tk)
    return sorted(set(out))


def cap_bucket(mc):
    if mc is None or not np.isfinite(mc) or mc <= 0:
        return "cap?"
    b = mc / 1e9
    return "mega>200" if b >= 200 else "large10-200" if b >= 10 else "mid2-10" if b >= 2 else "small<2"


def fund_maps():
    cap, sec = {}, {}
    for tk, mc, s in Fundamental.objects.order_by("ticker", "-date").values_list("ticker", "market_cap", "sector"):
        if tk not in cap:
            cap[tk] = cap_bucket(mc); sec[tk] = s or "sector?"
    return cap, sec


def run(limit=None):
    names = blue_chips()
    if limit:
        names = names[:limit]
    print(f"blue chips: {len(names)}", flush=True)
    cds = load_candles(names + ["SPY"])
    spy = cds.get("SPY")
    if spy is None or spy.empty:
        print("no SPY"); return
    spy_c = spy["Close"]
    capm, secm = fund_maps()

    trades = []     # per (name, trigger, drop, H): stock_ret, spy_ret, excess
    for tk in names:
        s = cds.get(tk)
        if s is None or s.empty or len(s) < 150:
            continue
        c = s["Close"]; r1 = c.pct_change()
        idx = c.index
        for drop in DROPS:
            hits = np.where(r1.values <= drop)[0]
            for i in hits:
                if i + max(HS) >= len(c):          # need room for the longest horizon
                    pass
                entry_d = idx[i]; entry_p = float(c.iloc[i])
                for H in HS:
                    j = i + H
                    if j >= len(c):
                        continue
                    exit_d = idx[j]
                    stock_ret = float(c.iloc[j]) / entry_p - 1.0
                    # SPY over the SAME dates
                    try:
                        sp0 = float(spy_c.asof(entry_d)); sp1 = float(spy_c.asof(exit_d))
                    except Exception:
                        continue
                    if not (np.isfinite(sp0) and np.isfinite(sp1)) or sp0 <= 0:
                        continue
                    spy_ret = sp1 / sp0 - 1.0
                    trades.append(dict(tk=tk, date=str(entry_d.date()), drop=drop, H=H,
                                       stock=stock_ret, spy=spy_ret, excess=stock_ret - spy_ret,
                                       cap=capm.get(tk, "cap?"), sector=secm.get(tk, "sector?"),
                                       year=entry_d.year))
    df = pd.DataFrame(trades)
    if df.empty:
        print("no trades"); return
    print(f"trades: {len(df)}  names {df['tk'].nunique()}  {df['date'].min()}..{df['date'].max()}", flush=True)

    # ---------- (1) per-trade excess vs SPY ----------
    def blk(sub):
        if len(sub) < 30:
            return None
        ex = sub["excess"].values
        t = float(ex.mean() / (ex.std(ddof=1) / np.sqrt(len(ex)))) if ex.std(ddof=1) > 0 else 0.0
        return dict(n=int(len(sub)), stock=round(float(sub["stock"].mean()) * 100, 2),
                    spy=round(float(sub["spy"].mean()) * 100, 2),
                    excess=round(float(ex.mean()) * 100, 2), excess_med=round(float(np.median(ex)) * 100, 2),
                    win_vs_spy=round(float((ex > 0).mean()) * 100, 1), t=round(t, 2))
    per = {}
    print("\n=== PER-TRADE excess vs SPY (buy dip close, hold H trading days) ===", flush=True)
    print(f"  {'seg':18}{'n':>6}{'stock%':>8}{'spy%':>7}{'excess%':>9}{'exMed%':>8}{'winVsSPY%':>10}{'t':>7}", flush=True)
    for drop in DROPS:
        for H in HS:
            sub = df[(df["drop"] == drop) & (df["H"] == H)]
            b = blk(sub)
            if not b:
                continue
            key = f"drop{int(drop*100)}_H{H}"; per[key] = b
            print(f"  {key:18}{b['n']:>6}{b['stock']:>8.2f}{b['spy']:>7.2f}{b['excess']:>9.2f}"
                  f"{b['excess_med']:>8.2f}{b['win_vs_spy']:>10.1f}{b['t']:>7.2f}", flush=True)

    # robustness: both halves + by cap/sector for the -5%/H63 cell
    base = df[(df["drop"] == -0.05) & (df["H"] == 63)].copy()
    half = {}
    if len(base) > 60:
        _sv = np.sort(base["date"].values); med_date = _sv[len(_sv) // 2]   # ISO strings sort correctly
        for lab, sub in [("H1", base[base["date"] <= med_date]), ("H2", base[base["date"] > med_date])]:
            b = blk(sub)
            if b:
                half[lab] = b
        print(f"\n  both-halves (-5%/H63): H1 excess {half.get('H1',{}).get('excess')}% (t{half.get('H1',{}).get('t')}) | "
              f"H2 excess {half.get('H2',{}).get('excess')}% (t{half.get('H2',{}).get('t')})", flush=True)
    seg_cap = {k: blk(base[base["cap"] == k]) for k in base["cap"].unique()}
    seg_sec = {k: blk(base[base["sector"] == k]) for k in base["sector"].unique()}
    by_year = {}
    for y in sorted(base["year"].unique()):
        b = blk(base[base["year"] == y])
        if b:
            by_year[int(y)] = {"excess": b["excess"], "n": b["n"], "win": b["win_vs_spy"]}

    # ---------- (2) overlapping EW BOOK vs SPY (H=63) ----------
    H = 63
    book = _book(df[df["drop"] == -0.05], cds, names, spy_c, H)

    payload = dict(computed_at=pd.Timestamp.utcnow().isoformat(), n_trades=int(len(df)),
                   n_names=int(df["tk"].nunique()), window=[df["date"].min(), df["date"].max()],
                   drops=DROPS, horizons=HS, per_trade=per,
                   both_halves=half, by_cap={k: v for k, v in seg_cap.items() if v},
                   by_sector={k: v for k, v in seg_sec.items() if v}, by_year=by_year, book=book,
                   note="Buy blue-chip at close on a <=-X% day, hold H trading days; excess=stock-SPY "
                        "over same dates. Book=overlapping EW of all positions open in last H days vs SPY. "
                        "CAVEATS: current-snapshot blue-chip membership (survivorship); overlapping "
                        "windows inflate t-stats; book is high-beta long equity.")
    Path("/app/.data/studies/bluechip_dip_stock.json").write_text(json.dumps(payload, default=str))
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(kind="bluechip_dip_stock",
            defaults=dict(computed_at=timezone.now(), payload=json.loads(json.dumps(payload, default=str))))
        print("\nsaved BacktestResult[bluechip_dip_stock]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)


def _book(sub, cds, names, spy_c, H):
    """Continuously-invested overlapping EW book: each day hold EW over every position opened in the
    last H trading days (a position = the name's forward return). Compare to SPY over the same span."""
    # per-name daily returns aligned to a common calendar (union of blue-chip trading days)
    rets = {}
    entries = defaultdict(list)     # name -> list of entry Timestamps
    for tk in names:
        s = cds.get(tk)
        if s is not None and not s.empty:
            rets[tk] = s["Close"].pct_change()
    for r in sub.itertuples():
        entries[r.tk].append(pd.Timestamp(r.date))
    if not entries:
        return {}
    cal = sorted(set().union(*[set(rets[t].index) for t in rets if t in entries]))
    cal = pd.DatetimeIndex(cal)
    # active_count[name] per day = entries in (day-H, day]; build weight then portfolio return
    tot_active = pd.Series(0.0, index=cal)
    contrib = pd.Series(0.0, index=cal)
    opens = pd.Series(0.0, index=cal); closes = pd.Series(0.0, index=cal)
    for tk, elist in entries.items():
        rr = rets.get(tk)
        if rr is None:
            continue
        rr = rr.reindex(cal)
        active = pd.Series(0.0, index=cal)
        for e in elist:
            pos = cal.searchsorted(e)
            active.iloc[pos + 1: pos + 1 + H] += 1.0      # invested the H days AFTER entry
            if pos + 1 < len(cal):
                opens.iloc[pos + 1] += 1.0
            if pos + 1 + H < len(cal):
                closes.iloc[pos + 1 + H] += 1.0
        tot_active += active
        contrib += (active * rr.fillna(0.0))
    port = (contrib / tot_active.replace(0, np.nan)).fillna(0.0)
    # cost = fraction of the book traded each day (opens+closes)/active * cost_bps (not a flat whole-book drag)
    turnover = ((opens + closes) / tot_active.replace(0, np.nan)).fillna(0.0).clip(upper=1.0)
    cost_daily = turnover * (COST_BPS / 1e4)
    n_trades = sum(len(v) for v in entries.values())
    invested_days = int((tot_active > 0).sum()) or 1
    eq_gross = (1 + port).cumprod()
    eq_net = (1 + port - cost_daily).cumprod()
    spy_al = spy_c.reindex(cal).ffill()
    spy_eq = spy_al / spy_al.iloc[0]

    def perf(eq):
        eq = eq.dropna()
        if len(eq) < 2:
            return {}
        r = eq.pct_change().dropna()
        yrs = (eq.index[-1] - eq.index[0]).days / 365.25 or 1e-9
        return dict(total=round(float(eq.iloc[-1] - 1) * 100, 1),
                    cagr=round((float(eq.iloc[-1]) ** (1 / yrs) - 1) * 100, 1),
                    sharpe=round(float(r.mean() / r.std() * np.sqrt(252)), 2) if r.std() > 0 else 0,
                    maxdd=round(float((eq / eq.cummax() - 1).min()) * 100, 1))
    g, nperf, sp = perf(eq_gross), perf(eq_net), perf(spy_eq)
    print(f"\n=== BOOK (-5% dips, hold {H}d, overlapping EW) vs SPY, same window ===", flush=True)
    print(f"  book GROSS: total {g.get('total')}% CAGR {g.get('cagr')}% Sh {g.get('sharpe')} DD {g.get('maxdd')}%", flush=True)
    print(f"  book NET  : total {nperf.get('total')}% CAGR {nperf.get('cagr')}% Sh {nperf.get('sharpe')} DD {nperf.get('maxdd')}%", flush=True)
    print(f"  SPY       : total {sp.get('total')}% CAGR {sp.get('cagr')}% Sh {sp.get('sharpe')} DD {sp.get('maxdd')}%", flush=True)
    print(f"  invested days {invested_days}/{len(cal)} ({invested_days/len(cal)*100:.0f}%), trades {n_trades}", flush=True)
    return dict(gross=g, net=nperf, spy=sp, invested_pct=round(invested_days / len(cal) * 100, 0),
                n_trades=n_trades, H=H)


if __name__ == "__main__":
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    run(limit=lim)
