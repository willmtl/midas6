# Wheel + monthly put spread on the cheapest sector (user: "focus the 4% or wheel in that cheap sector"), 2026-12-26.
# Cheapest = lowest sector-specific valuation score (backend/sector_value_rotation.py -> .cache/sector_spec_z.csv) among the
# 6 SPDR sectors with EOD chains, picked at each month-end for the next month. Same wheel as etf_wheels.py (7d 0.20 puts, 0.50
# calls on down+intra days, close-based) and the stack's monthly 2/8% OTM put spread (spread() from _stack_iter_helpers.py:
# x1 notional, re-bought monthly and after a +3% rally, 4x take profit, mid fills, $0.65 a leg). Compared with QQQ, same rules.
# shortcut: the rotating book stitches each sector's own daily returns, so switching costs and open positions carried across a
# switch are ignored (flatters the rotation); upgrade to one wheel that closes and reopens on the switch if it ever looks good.
# Not ported: the weekly double calendar and held-shares put spread (QQQ-only stack legs).
#   deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/swing_wheel/cheap_sector_wheel.py
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
CAP, SECT = 422_594, ("XLE", "XLF", "XLI", "XLK", "XLP", "XLV")
h = open('engine/experiments/_stack_iter_helpers.py').read()
exec(h[:h.index('_b6 =')])   # spread() only; it reads t, bt, S, sess, e from this namespace


def st(r):
    f = lambda r: "%6.2f / %5.2f / %7.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5,
                                             ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"


W, WS = {}, {}
for tk in SECT + ("QQQ",):
    bt = Backtest(dataclasses.replace(Config(), universe=(tk, "QQQ")), "2020-03-02")
    w = WH.wheel(bt, tk, calls=WH.rules(bt, tk)["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, marks=True)[0]
    t, S = bt.t[tk], bt.t[tk].close
    sess, e = w.index, w
    first = set(pd.Series(sess, sess).groupby(sess.to_period('M')).first())
    fr, last = set(), None
    for d in sess:   # monthly buy + re-buy after a +3% rally (F3 in stack_iter_check)
        if d in first or (last is not None and S[d] >= 1.03 * S[last]):
            fr.add(d); last = d
    sp = spread(fr=fr, k=4)[0]
    W[tk], WS[tk] = w.pct_change().fillna(0), (w + sp).pct_change().fillna(0)
    print(f"{tk}: wheel {st(W[tk])}   wheel+spread {st(WS[tk])}", flush=True)

z = pd.read_csv('engine/.cache/sector_spec_z.csv', index_col=0, parse_dates=True)[list(SECT)]
pick = z.idxmin(axis=1).dropna()                                  # month-end signal
day_pick = pick.reindex(W['QQQ'].index.to_period('M').to_timestamp('M') - pd.offsets.MonthEnd(1)).values
idx = W['QQQ'].index
ok = pd.notna(day_pick)
print(f"\nmonths held: {pd.Series(pick[pick.index >= idx[0] - pd.offsets.MonthEnd(1)]).value_counts().to_dict()}")
print(f"{'':28s} CAGR / Sharpe / DD   full | 2020-23 | 2024+")
for lab, R in (("wheel", W), ("wheel + put spread", WS)):
    rot = pd.Series([R[p].get(d, 0.0) if isinstance(p, str) else np.nan for d, p in zip(idx, day_pick)], idx)[ok]
    ew = pd.DataFrame({k: R[k] for k in SECT}).reindex(idx).mean(axis=1)[ok]
    print(f"cheapest sector {lab:12s} {st(rot)}")
    print(f"equal-weight 6   {lab:12s} {st(ew)}")
    print(f"QQQ              {lab:12s} {st(R['QQQ'][ok])}")
    x = rot - R['QQQ'][ok]
    print(f"  cheapest vs QQQ daily: corr {rot.corr(R['QQQ'][ok]):.2f}, months it beat QQQ "
          f"{100 * ((1 + x).groupby(x.index.to_period('M')).prod() > 1).mean():.0f}%")
# ❌ 2026-12-26 refuted (engine/reports/cheap_sector_wheel.md): cheapest sector wheel 8.35 / 0.58, + spread 8.33 / 0.53 vs QQQ 29.09 / 1.53, 28.90 / 1.93.
