# Wheel + monthly put spread on the highest-beta stock of each sector (user: "what about the most beta stock of each sector",
# 2026-12-26), follow-up to cheap_sector_wheel.py (sector ETFs wheel 3-13% CAGR vs QQQ 29%).
# Pool = the sector ETF's first N-PORT roster (2019-Q3/Q4, frozen so later winners like PLTR/APP/SMCI can't enter) that has EOD
# chains every year 2020-2025. Each month-end: highest trailing 126-session beta (chains start 2020) in each sector, held next month.
# shortcut: beta vs QQQ (already loaded), not SPY; only the within-sector rank matters. Same stitching shortcut as
# cheap_sector_wheel.py (switching costs ignored, flatters rotation). Chains exist only for names someone fetched: residual bias.
#   cp backend/_in/nport_rosters.json backend/_in/sector_spec_z.csv engine/.cache/   (inputs)
#   deck-stack exec backend -- sh -c 'cd /app && PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/swing_wheel/top_beta_wheel.py'
import dataclasses, json, os, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
CAP = 422_594
h = open('engine/experiments/_stack_iter_helpers.py').read()
exec(h[:h.index('_b6 =')])   # spread() only; it reads t, bt, S, sess, e from this namespace


def st(r):
    f = lambda r: "%6.2f / %5.2f / %7.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5,
                                             ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"


ros, C = json.load(open('engine/.cache/nport_rosters.json')), 'engine/.cache/chain_eod'
POOL = {}
for etf in ("XLC", "XLY", "XLP", "XLE", "XLF", "XLV", "XLI", "XLK", "XLB", "XLRE", "XLU"):
    first = ros.get(etf, {}) and ros[etf][min(ros[etf])]
    POOL[etf] = [t for t in first or [] if all(os.path.exists(f'{C}/{t.replace("-", ".")}/{y}.parquet') for y in range(2020, 2026))]
POOL = {k: v for k, v in POOL.items() if v}
print("pool:", POOL, flush=True)

W, WS, CL = {}, {}, {}
for tk in sorted({t for v in POOL.values() for t in v}) + ["QQQ"]:
    try:
        bt = Backtest(dataclasses.replace(Config(), universe=(tk, "QQQ")), "2020-03-02")
        w = WH.wheel(bt, tk, calls=WH.rules(bt, tk)["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, marks=True)[0]
    except Exception as x:
        print(f"{tk}: skipped ({x})", flush=True); continue
    t, S = bt.t[tk], bt.t[tk].close
    sess, e = w.index, w
    first = set(pd.Series(sess, sess).groupby(sess.to_period('M')).first())
    fr, last = set(), None
    for d in sess:
        if d in first or (last is not None and S[d] >= 1.03 * S[last]):
            fr.add(d); last = d
    sp = spread(fr=fr, k=4)[0]
    W[tk], WS[tk], CL[tk] = w.pct_change().fillna(0), (w + sp).pct_change().fillna(0), bt.t[tk].close
    print(f"{tk}: wheel {st(W[tk])}   wheel+spread {st(WS[tk])}", flush=True)

px = pd.DataFrame(CL).pct_change()
beta = (px.rolling(126).cov(px.QQQ).div(px.QQQ.rolling(126).var(), axis=0)).resample('ME').last()
idx = W['QQQ'].index[W['QQQ'].index >= '2020-10-01']
mon = (idx.to_period('M').to_timestamp('M') - pd.offsets.MonthEnd(1))
pick = {s: beta[[t for t in v if t in W]].dropna(how='all').idxmax(axis=1) for s, v in POOL.items() if any(t in W for t in v)}
print("\nmost-picked:", {s: p[p.index >= mon[0]].value_counts().head(3).to_dict() for s, p in pick.items()})
z = pd.read_csv('engine/.cache/sector_spec_z.csv', index_col=0, parse_dates=True)[list(pick)].idxmin(axis=1)
print(f"{'':34s} CAGR / Sharpe / DD   full | 2020-23 | 2024+")
for lab, R in (("wheel", W), ("wheel + put spread", WS)):
    rows = {s: pd.Series([R[pick[s].get(m)].get(d, 0.0) if isinstance(pick[s].get(m), str) else np.nan
                          for d, m in zip(idx, mon)], idx) for s in pick}
    top = pd.DataFrame(rows)
    ch = pd.Series([top.at[d, z.get(m)] if isinstance(z.get(m), str) else np.nan for d, m in zip(idx, mon)], idx)
    allp = pd.DataFrame({t: R[t] for v in POOL.values() for t in v if t in R}).reindex(idx).mean(axis=1)
    print(f"top-beta each sector, equal  {lab:12s} {st(top.mean(axis=1).dropna())}")
    print(f"top-beta of cheapest sector  {lab:12s} {st(ch.dropna())}")
    print(f"all pool stocks, equal       {lab:12s} {st(allp)}")
    print(f"QQQ                          {lab:12s} {st(R['QQQ'][idx])}")
    for s in top: print(f"   {s:5s} top-beta {st(top[s].dropna())}")
# ❌ 2026-12-26 refuted (engine/reports/top_beta_sector.md): top-beta each sector wheel 11.26 / 1.08, + spread 9.43 / 1.10; cheapest
# sector top-beta 5.43 / 0.45; QQQ same window 23.35 / 1.40, 23.29 / 1.81. Edge over plain pool only 2024+.
