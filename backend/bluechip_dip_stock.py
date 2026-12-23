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

    # ---------- (1b) BUY DIP + sell a CALL ABOVE the expected bounce (at entry) ----------
    cc = _covered_above_bounce(df, cds)
    # ---------- (1c) BUY DIP, ride uncapped to recovery, THEN sell a covered call ----------
    cc_late = _covered_after_bounce(names, cds)

    # ---------- (1d) SELL PUT vs BUY STOCK, conditioned on TREND (uptrend vs falling knife) ----------
    pvt = _put_vs_stock_by_trend(names, cds)

    # ---------- (2) overlapping EW BOOK vs SPY (H=63) ----------
    H = 63
    book = _book(df[(df["drop"] == -0.05) & (df["H"] == H)], cds, names, spy_c, H)   # one row per entry (df has one per H)

    payload = dict(computed_at=pd.Timestamp.now("UTC").isoformat(), n_trades=int(len(df)),
                   n_names=int(df["tk"].nunique()), window=[df["date"].min(), df["date"].max()],
                   drops=DROPS, horizons=HS, per_trade=per,
                   both_halves=half, by_cap={k: v for k, v in seg_cap.items() if v},
                   by_sector={k: v for k, v in seg_sec.items() if v}, by_year=by_year, book=book,
                   covered_above_bounce=cc, covered_after_bounce=cc_late, put_vs_stock_by_trend=pvt,
                   note="Buy blue-chip at close on a <=-X% day, hold H trading days; excess=stock-SPY "
                        "over same dates. Book=overlapping EW of all positions open in last H days vs SPY. "
                        "CAVEATS: current-snapshot blue-chip membership (survivorship); overlapping "
                        "windows inflate t-stats; book is high-beta long equity.")
    _dst = Path("/app/.data/studies/bluechip_dip_stock.json")
    _tmp = _dst.with_name(_dst.name + ".tmp")
    _tmp.write_text(json.dumps(payload, default=str))
    os.replace(_tmp, _dst)
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(kind="bluechip_dip_stock",
            defaults=dict(computed_at=timezone.now(), payload=json.loads(json.dumps(payload, default=str))))
        print("\nsaved BacktestResult[bluechip_dip_stock]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)


def _bs_call(S, K, T, sig, r=0.04):
    import math
    from statistics import NormalDist
    if sig <= 0 or T <= 0 or S <= 0 or K <= 0:
        return max(0.0, S - K)
    d1 = (math.log(S / K) + (r + 0.5 * sig * sig) * T) / (sig * math.sqrt(T))
    d2 = d1 - sig * math.sqrt(T)
    N = NormalDist().cdf
    return S * N(d1) - K * math.exp(-r * T) * N(d2)


def _covered_above_bounce(df, cds):
    """Your idea: after buying the dip, sell a CALL struck ABOVE the expected bounce so the move isn't
    capped. Per trade: covered_ret = min(stock_ret, B) + call_premium_yield, where the call strike is
    +B% above entry and premium is BS-priced off trailing 63d realized vol (CONSERVATIVE — no VRP, so
    real premium is higher). Buffers B chosen around/above the expected bounce. vs just buying the dip."""
    # trailing 63d annualized realized vol per name
    rvmap = {}
    for tk in df["tk"].unique():
        s = cds.get(tk)
        if s is not None and not s.empty:
            rvmap[tk] = s["Close"].pct_change().rolling(63, min_periods=30).std() * np.sqrt(252)
    BUFFERS = (0.10, 0.20, 0.30)
    rows = []
    for r in df.itertuples():
        rv = rvmap.get(r.tk)
        if rv is None:
            continue
        vol = rv.asof(pd.Timestamp(r.date)); vol = float(vol) if pd.notna(vol) else 0.35
        T = r.H / 252.0
        for B in BUFFERS:
            prem = _bs_call(1.0, 1.0 + B, T, vol)          # per $1 of stock; strike = entry*(1+B)
            capped = min(r.stock, B)                        # called away if stock rises past +B
            rows.append(dict(drop=r.drop, H=r.H, B=B, called=(r.stock > B),
                             covered=capped + prem, buy_dip=r.stock, spy=r.spy))
    v = pd.DataFrame(rows)
    if v.empty:
        return {}
    out = {}
    print("\n=== BUY DIP + sell CALL above the bounce (BS prem off realized vol = conservative) ===", flush=True)
    print(f"  {'seg':20}{'n':>6}{'buyDip%':>9}{'covered%':>10}{'cov-dip%':>10}{'cov-SPY%':>10}{'called%':>9}", flush=True)
    for drop in DROPS:
        for H in (63, 126):
            for B in BUFFERS:
                sub = v[(v["drop"] == drop) & (v["H"] == H) & (v["B"] == B)]
                if len(sub) < 30:
                    continue
                bd = float(sub["buy_dip"].mean()); cov = float(sub["covered"].mean())
                b = dict(n=int(len(sub)), buy_dip=round(bd * 100, 2), covered=round(cov * 100, 2),
                         cov_minus_dip=round((cov - bd) * 100, 2),
                         cov_minus_spy=round((cov - float(sub["spy"].mean())) * 100, 2),
                         called=round(float(sub["called"].mean()) * 100, 1))
                key = f"drop{int(drop*100)}_H{H}_B{int(B*100)}"; out[key] = b
                print(f"  {key:20}{b['n']:>6}{b['buy_dip']:>9.2f}{b['covered']:>10.2f}"
                      f"{b['cov_minus_dip']:>10.2f}{b['cov_minus_spy']:>10.2f}{b['called']:>9.1f}", flush=True)
    return out


def _bs_put(S, K, T, sig, r=0.04):
    import math
    return _bs_call(S, K, T, sig, r) - S + K * math.exp(-r * T)


def _put_vs_stock_by_trend(names, cds):
    """Your point: the put beats the stock when the dip DOESN'T bounce (flat/down). Can we select those
    ex-ante by TREND? Uptrend dip (price > 200d MA) = expected bounce -> buy stock. Downtrend dip
    (falling knife, price < 200d MA) = expected to keep sliding -> the put's cushion should win.
    Synthetic OTM put: strike = entry*(1-M); BS premium off realized vol (CONSERVATIVE). Both returns
    on $1 of deployed capital: stock = underK/entry-1; CSP = (prem*(1-f) - max(0,K-underK))/K."""
    M = 0.05; FR = 0.0
    rows = []
    for tk in names:
        s = cds.get(tk)
        if s is None or s.empty or len(s) < 220:
            continue
        c = s["Close"]; arr = c.values; n = len(arr)
        r1 = c.pct_change().values
        ma = c.rolling(200, min_periods=150).mean().values
        rvv = (c.pct_change().rolling(63, min_periods=30).std() * np.sqrt(252)).values
        for drop in DROPS:
            for i in np.where(r1 <= drop)[0]:
                if i < 1 or not np.isfinite(ma[i]) or arr[i] <= 0:
                    continue
                trend = "up" if arr[i] > ma[i] else "down"
                entry = arr[i]; K = entry * (1 - M)
                vol = rvv[i] if np.isfinite(rvv[i]) else 0.35
                for H in (63, 126):
                    je = i + H
                    if je >= n:
                        continue
                    underK = arr[je]
                    stock_ret = underK / entry - 1.0
                    prem = _bs_put(entry, K, H / 252.0, vol)
                    put_ret = (prem * (1 - FR) - max(0.0, K - underK)) / K
                    rows.append(dict(drop=drop, H=H, trend=trend, stock=stock_ret, put=put_ret))
    v = pd.DataFrame(rows)
    if v.empty:
        return {}
    out = {}
    print("\n=== SELL PUT (strike -5%) vs BUY STOCK, by TREND at the dip (synthetic put, conservative) ===", flush=True)
    print(f"  {'seg':20}{'n':>7}{'stock%':>8}{'put%':>8}{'put-stock%':>12}{'putWins%':>10}", flush=True)
    for drop in DROPS:
        for H in (63, 126):
            for tr in ("up", "down"):
                sub = v[(v["drop"] == drop) & (v["H"] == H) & (v["trend"] == tr)]
                if len(sub) < 30:
                    continue
                st = float(sub["stock"].mean()); pu = float(sub["put"].mean())
                b = dict(n=int(len(sub)), stock=round(st * 100, 2), put=round(pu * 100, 2),
                         put_minus_stock=round((pu - st) * 100, 2),
                         put_wins=round(float((sub["put"] > sub["stock"]).mean()) * 100, 1))
                out[f"drop{int(drop*100)}_H{H}_{tr}"] = b
                print(f"  drop{int(drop*100)}_H{H}_{tr:<5}{'':>2}{b['n']:>7}{b['stock']:>8.2f}{b['put']:>8.2f}"
                      f"{b['put_minus_stock']:>12.2f}{b['put_wins']:>10.1f}", flush=True)
    return out


def _covered_after_bounce(names, cds):
    """Your refinement: ride the dip uncapped until the price RECOVERS to its pre-drop level, THEN
    sell a covered call for the remaining hold (harvest premium on the post-bounce leg, where the easy
    move is done). leg1 = entry->recovery (uncapped, the edge); leg2 = recovery->H capped at strike
    (+B% above the recovered price) + BS premium (conservative, realized vol). If it never recovers
    within H, no call is sold (just hold). vs just buying the dip."""
    BUFFERS = (0.05, 0.10, 0.20)
    rows = []
    for tk in names:
        s = cds.get(tk)
        if s is None or s.empty or len(s) < 150:
            continue
        c = s["Close"]; arr = c.values; n = len(arr)
        r1 = c.pct_change().values
        rvv = (c.pct_change().rolling(63, min_periods=30).std() * np.sqrt(252)).values
        for drop in DROPS:
            hits = np.where(r1 <= drop)[0]
            for i in hits:
                if i < 1:
                    continue
                pre = arr[i - 1]; entry = arr[i]
                if not (entry > 0 and np.isfinite(pre)):
                    continue
                for H in (63, 126):
                    je = i + H
                    if je >= n:
                        continue
                    buy_dip = arr[je] / entry - 1.0
                    win = arr[i + 1: je + 1]
                    rec = np.where(win >= pre)[0]                 # first recovery to pre-drop level
                    for B in BUFFERS:
                        if len(rec) == 0:
                            covered_late = buy_dip               # never recovered -> no call, just hold
                        else:
                            r = i + 1 + int(rec[0])
                            leg1 = arr[r] / entry - 1.0
                            leg2_stock = arr[je] / arr[r] - 1.0
                            vol = rvv[r] if (r < n and np.isfinite(rvv[r])) else 0.35
                            T = max(je - r, 1) / 252.0
                            prem = _bs_call(1.0, 1.0 + B, T, vol)
                            leg2 = min(leg2_stock, B) + prem
                            covered_late = (1 + leg1) * (1 + leg2) - 1.0
                        rows.append(dict(drop=drop, H=H, B=B, buy_dip=buy_dip, covered_late=covered_late,
                                         recovered=(len(rec) > 0)))
    v = pd.DataFrame(rows)
    if v.empty:
        return {}
    out = {}
    print("\n=== BUY DIP, ride to recovery, THEN sell covered call (your refinement) ===", flush=True)
    print(f"  {'seg':20}{'n':>6}{'buyDip%':>9}{'covLate%':>10}{'cov-dip%':>10}{'recov%':>9}", flush=True)
    for drop in DROPS:
        for H in (63, 126):
            for B in BUFFERS:
                sub = v[(v["drop"] == drop) & (v["H"] == H) & (v["B"] == B)]
                if len(sub) < 30:
                    continue
                bd = float(sub["buy_dip"].mean()); cl = float(sub["covered_late"].mean())
                b = dict(n=int(len(sub)), buy_dip=round(bd * 100, 2), cov_late=round(cl * 100, 2),
                         cov_minus_dip=round((cl - bd) * 100, 2),
                         recov=round(float(sub["recovered"].mean()) * 100, 1))
                out[f"drop{int(drop*100)}_H{H}_B{int(B*100)}"] = b
                print(f"  drop{int(drop*100)}_H{H}_B{int(B*100):<4}{'':>2}{b['n']:>6}{b['buy_dip']:>9.2f}"
                      f"{b['cov_late']:>10.2f}{b['cov_minus_dip']:>10.2f}{b['recov']:>9.1f}", flush=True)
    return out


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
    cost_daily = turnover * (COST_BPS / 2 / 1e4)   # COST_BPS is round-trip; opens and closes each pay half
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
                    maxdd=round(float((eq / eq.cummax().clip(lower=1) - 1).min()) * 100, 1))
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
