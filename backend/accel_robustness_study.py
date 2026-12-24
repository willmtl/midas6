#!/usr/bin/env python3
"""ACCELERATION ROBUSTNESS — is accel = pct_change(3) - pct_change(3).shift(3) a real edge or a lucky window?
The flagship engine's window sweep (accel_window_study) only spans ~52 months (stock fundamentals limit it) and
showed an isolated peak at w=3 (Sh 0.89 / 0.62 / 1.39 / 0.89 for w=1..4). Here the stock-pick layer is dropped
so the SECTOR SIGNAL ALONE can be tested on the full ETF candle history:
  - windows w = 1..6 plus rank-blends (2,3,4) and (1..6), plain 3mo velocity as reference;
  - rebalance ANCHOR day 7 / 15 / 22 / month-end (a real edge should not depend on the calendar);
  - first-half vs second-half split.
Book = top third of available sector ETFs by signal, equal-weight, held to the next anchor. Benchmark = equal-
weight of ALL available ETFs (pure selection skill), SPY shown too. Excess t-stat = mean/std*sqrt(n) of monthly
(book - EW). -> BacktestResult[accel_robustness].
Run: MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/accel_robustness_study.py
"""
import os, json, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()

import config
from seq_fundamental_study import load_candles
from trend_stock_studies import CRYPTO
from backtest_lowpb import BENCH

TOP_FRAC = 1 / 3      # top third of whatever ETFs exist at that date (early history has far fewer ETFs)
COST = 0.001          # 10bps round-trip on liquid sector ETFs
ANCHORS = (7, 15, 22, 31)   # 31 = month-end


def _monthly_at(close, day):
    """Daily close frame -> one row per month: last close on/before `day` of that month."""
    s = close[close.index.day <= day]
    s = s.groupby(s.index.to_period("M")).tail(1)
    end = close.index[-1]                       # data ends before this month's anchor -> partial row, drop it
    anchor = min(end.replace(day=1) + pd.offsets.MonthEnd(0), end.replace(day=1) + pd.Timedelta(days=day - 1))
    anchor = anchor - pd.offsets.BDay(0) if anchor.weekday() < 5 else anchor - pd.offsets.BDay(1)
    return s.iloc[:-1] if len(s) and s.index[-1].to_period("M") == end.to_period("M") and end < anchor else s


def _signals(m):
    pc = lambda w: m.pct_change(w, fill_method=None)
    sig = {f"accel_{w}": pc(w) - pc(w).shift(w) for w in range(1, 7)}
    rk = lambda w: sig[f"accel_{w}"].rank(axis=1, pct=True)
    sig["blend_2_3_4"] = (rk(2) + rk(3) + rk(4)) / 3
    sig["blend_1to6"] = sum(rk(w) for w in range(1, 7)) / 6
    sig["velocity_3"] = pc(3)
    return sig


def _stats(book, ew, spy, turn):
    b, e = np.asarray(book), np.asarray(ew)
    n = len(b)
    if n < 12:
        return None
    x = b - e
    eq = np.cumprod(1 + b)
    ann = lambda r: (np.prod(1 + r) ** (12 / len(r)) - 1) * 100
    h = n // 2
    tstat = lambda r: float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))) if r.std(ddof=1) > 0 else 0.0
    return dict(
        n=n, ann=round(ann(b), 1), ann_ew=round(ann(e), 1), ann_spy=round(ann(np.asarray(spy)), 1),
        net_ann=round(ann(b - np.asarray(turn) * COST), 1),
        sharpe=round(float(b.mean() / b.std(ddof=1) * np.sqrt(12)), 2),
        dd=round(float((eq / np.maximum(np.maximum.accumulate(eq), 1.0) - 1).min() * 100), 1),
        xs_ann=round(float(x.mean() * 12 * 100), 2), xs_t=round(tstat(x), 2),
        xs_t_h1=round(tstat(x[:h]), 2), xs_t_h2=round(tstat(x[h:]), 2),
        hit=round(float((x > 0).mean() * 100), 1), turn=round(float(np.mean(turn) * 100), 1))


def _run(sig, fwd, spy_fwd):
    book, ew, spy, turn, prev = [], [], [], [], None
    for d in sig.index:
        row = sig.loc[d].dropna()
        f = fwd.loc[d, row.index].dropna()
        row = row[f.index]
        sp = spy_fwd.get(d, np.nan)
        if len(row) < 3 or not np.isfinite(sp):
            continue
        top = set(row.sort_values(ascending=False).head(max(1, round(len(row) * TOP_FRAC))).index)
        book.append(float(f[list(top)].mean())); ew.append(float(f.mean())); spy.append(float(sp))
        turn.append(1.0 - len(prev & top) / len(top) if prev else 0.0)
        prev = top
    return book, ew, spy, turn


def build():
    etf_tk = [e for e in config.SECTOR_ETFS.values() if e not in CRYPTO]
    daily = load_candles(etf_tk + [BENCH])
    close = pd.DataFrame({t: d["Close"] for t, d in daily.items() if t in etf_tk}).sort_index()
    spy_d = daily[BENCH]["Close"].reindex(close.index).ffill(limit=5)
    close = close.ffill(limit=5)        # union calendar: bridge holiday mismatches, not delistings
    print(f"{close.shape[1]} ETFs | {close.index[0].date()} -> {close.index[-1].date()} | "
          f"ETFs with data by year: " + ", ".join(f"{y}:{int(c)}" for y, c in
                                                   close.notna().groupby(close.index.year).any().sum(axis=1).items()
                                                   if y % 5 == 0), flush=True)
    res = {}
    for day in ANCHORS:
        m = _monthly_at(close, day)
        spy_m = _monthly_at(spy_d.to_frame("SPY"), day)["SPY"].reindex(m.index)
        fwd = m.shift(-1) / m - 1
        spy_fwd = (spy_m.shift(-1) / spy_m - 1).to_dict()
        for name, sig in _signals(m).items():
            s = _stats(*_run(sig, fwd, spy_fwd))
            if s:
                res.setdefault(name, {})[f"day{day}"] = s

    print(f"\n=== EXCESS vs EW-ALL (ann %, t-stat) by rebalance anchor ===", flush=True)
    print(f"  {'signal':12} " + " ".join(f"{'day' + str(d):>16}" for d in ANCHORS) + f" {'h1 t':>6} {'h2 t':>6}", flush=True)
    for name, by in res.items():
        me = by.get("day31", {})
        cells = " ".join(f"{by[f'day{d}']['xs_ann']:>7}% t{by[f'day{d}']['xs_t']:>6}" if f"day{d}" in by
                         else f"{'-':>16}" for d in ANCHORS)
        print(f"  {name:12} {cells} {me.get('xs_t_h1', '-'):>6} {me.get('xs_t_h2', '-'):>6}", flush=True)
    print(f"\n=== MONTH-END detail ===", flush=True)
    for name, by in res.items():
        s = by.get("day31")
        if s:
            print(f"  {name:12} n{s['n']} ann {s['ann']}% (EW {s['ann_ew']}%, SPY {s['ann_spy']}%) net {s['net_ann']}% "
                  f"Sh {s['sharpe']} DD {s['dd']}% hit {s['hit']}% turn {s['turn']}%", flush=True)

    a3 = res.get("accel_3", {})
    a3_ts = [a3[f"day{d}"]["xs_t"] for d in ANCHORS if f"day{d}" in a3]
    bl = res.get("blend_2_3_4", {}).get("day31", {})
    robust = bool(a3_ts and min(a3_ts) > 1.0 and bl.get("xs_t", 0) > 1.5
                  and a3.get("day31", {}).get("xs_t_h1", 0) > 0 and a3.get("day31", {}).get("xs_t_h2", 0) > 0)
    return {
        "computed_at": pd.Timestamp.now("UTC").isoformat(),
        "params": {"top_frac": TOP_FRAC, "cost_roundtrip": COST, "anchors": list(ANCHORS), "benchmark": "EW all ETFs"},
        "results": res, "robust": robust,
        "verdict": (f"accel_3 excess t across anchors {a3_ts}; blend_2_3_4 month-end t {bl.get('xs_t')}. "
                    + ("ROBUST: edge survives other windows, anchors and both halves."
                       if robust else "NOT ROBUST on at least one check (anchor, blend or half-split) — see table.")),
        "caveat": "ETF-only (no stock-pick layer, no P/B screen), so it tests the SECTOR SIGNAL, not the flagship book. "
                  "Universe = today's config ETFs (survivorship: dead sector ETFs missing). Close not total-return.",
    }


def main():
    p = build()
    from pathlib import Path
    _dst = Path("/app/.data/studies/accel_robustness.json")
    _tmp = _dst.with_name(_dst.name + ".tmp")
    _tmp.write_text(json.dumps(p, indent=2, default=str))
    os.replace(_tmp, _dst)
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(
            kind="accel_robustness", defaults={"payload": json.loads(json.dumps(p, default=str)), "computed_at": timezone.now()})
        print("Saved BacktestResult[accel_robustness]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)
    print("\n" + p["verdict"], flush=True)


if __name__ == "__main__":
    main()
