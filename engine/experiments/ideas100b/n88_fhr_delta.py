"""New idea 88 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: the first-hour range sets the put delta.
QQQ weekly cash-secured put, Friday 15:50 entry (chain_1550, puts.py cycles: 5-9 DTE, Black-Scholes delta, fills at mid).
Signal known at 10:30 on the entry day: first-hour range (09:30-10:30 high - low, bars5m) / open, divided by its mean over the
prior 20 sessions. Mappings (2 variants; thresholds fixed in advance, not fitted):
  calm-sells-more: ratio < 0.8 -> 0.25 delta, ratio > 1.25 -> 0.15, else 0.20
  wild-sells-more: the reverse (ratio > 1.25 -> 0.25, ratio < 0.8 -> 0.15)
against a fixed 0.20 delta, IS 2020-23 vs OOS 2024+, and with the 10 best cycles dropped."""
import sys, glob, os
sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
import numpy as np, pandas as pd
CP = 'engine/.cache/studies/ideas100b_qqq_fhr.parquet'
if not os.path.exists(CP):
    R = {}
    for fn in sorted(glob.glob('engine/.cache/bars5m/QQQ/20*.parquet')):
        d = pd.read_parquet(fn); d.index = pd.to_datetime(d.index)
        h = d[(d.index.hour * 60 + d.index.minute >= 570) & (d.index.hour * 60 + d.index.minute < 630)]
        if len(h) >= 10: R[pd.Timestamp(os.path.basename(fn)[:10])] = (h.high.max() - h.low.min()) / h.open.iloc[0]
    pd.Series(R, name='fhr').to_frame().to_parquet(CP)
fh = pd.read_parquet(CP).fhr.sort_index()
ratio = fh / fh.rolling(20, min_periods=15).mean().shift(1)
print(f"first-hour range days {len(fh)} ({fh.index[0].date()} .. {fh.index[-1].date()}); ratio quantiles "
      + " ".join(f"{q:.0%}:{ratio.quantile(q):.2f}" for q in (.1, .25, .5, .75, .9)))
ch = P.cycles('QQQ')
picks = {d: P.pick(ch, d) for d in (.15, .20, .25)}
base = picks[.20]
rt = ratio.reindex(base.index)
print(f"cycles {len(base)}, with ratio {rt.notna().sum()}; share calm (<0.8) {(rt < .8).mean():.0%}, wild (>1.25) {(rt > 1.25).mean():.0%}")
def mk(lo_d, hi_d):
    out = base.copy()
    for d in base.index:
        r = rt.get(d, np.nan)
        k = lo_d if r < .8 else hi_d if r > 1.25 else .20
        if d in picks[k].index: out.loc[d] = picks[k].loc[d]
    return out
def show(nm, s):
    P.wk(nm, s)
    r = s.ret; rd = r.drop(r.nlargest(10).index)
    print(f"    ex 10 best cycles: mean {rd.mean() * 1e4:6.1f} bp/wk, Sharpe {rd.mean() / rd.std() * 52 ** .5:5.2f}; "
          f"IS mean {r[:'2023'].mean() * 1e4:5.1f} OOS mean {r['2024':].mean() * 1e4:5.1f} bp")
for k in (.15, .20, .25): show(f"fixed {k:.2f} delta", picks[k].reindex(base.index).dropna(subset=['ret']))
show("calm-sells-more (calm .25 / wild .15)", mk(.25, .15))
show("wild-sells-more (wild .25 / calm .15)", mk(.15, .25))
# per bucket: does the ratio sort next-week put returns (0.20 delta) at all?
print("\n0.20-delta cycle return by first-hour-range bucket (bp): ")
for nm, m in (('IS', base.index < '2024'), ('OOS', base.index >= '2024')):
    b = pd.cut(rt[m], [0, .8, 1.25, 99], labels=['calm', 'mid', 'wild'])
    print(f"  {nm}: " + " | ".join(f"{k} n {len(g)} med {g.median() * 1e4:5.1f} mean {g.mean() * 1e4:6.1f} p5 {g.quantile(.05) * 1e4:6.0f}"
                                   for k, g in base.ret[m].groupby(b, observed=True)))
