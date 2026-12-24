# Idea 97: when BTC-QQQ downside correlation is rising, which hedge works on days both fall?
# Book per $100: 85 QQQ + 15 IBIT (the BTC sleeve). Equal monthly budget 0.3% of the book, first session of each month:
#   IBIT 90% put ~35 DTE, QQQ 95% put ~35 DTE (15:50 chains, buy at ask, mark at mid, settle intrinsic), or
#   "smaller BTC": cut IBIT from 15 to 10 (the budget is spent as forgone upside rather than premium).
# Regime: 60d correlation of IBIT and QQQ daily returns on days QQQ falls, rising = above its level 20 sessions earlier
# (by more than 0.1). Scored on days both IBIT and QQQ fall, split by regime, and over all days.
import os, sys, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opts
Y = pd.read_parquet('yf.parquet'); px = pd.DataFrame({k: Y[k]['Close'] for k in ('IBIT', 'QQQ')}).dropna()
CI = opts.chains('IBIT')
qf = sorted(glob.glob(f'{opts.STORE}/QQQ/202[4-5].parquet')) + [sorted(glob.glob(f'{opts.STORE}/QQQ/2026_*.parquet'))[-1]]
CQ = opts.chains('QQQ', qf)
days = px.index[(px.index >= CI.index.get_level_values(0).min()) & (px.index <= CI.index.get_level_values(0).max())]
days = days.intersection(CQ.index.get_level_values(0).unique())
r = px.pct_change()
dc = r.QQQ.where(r.QQQ < 0).rolling(60, min_periods=20).corr(r.IBIT.where(r.QQQ < 0))   # pairs where QQQ fell
rising = (dc - dc.shift(20) > .1).reindex(days)
first = set(pd.Series(days, days).groupby(days.to_period('M')).first())
BOOK = 100.0

def monthly_put(C, S, m, dte=35):
    pnl = pd.Series(0.0, days); pos = None; held = 0.0
    for d in days:
        if pos is not None:
            roll = d in first or d >= pos['x']
            v = opts.spread_value(C, d, 'P', pos['x'], pos['k'], [1], S[d], 'sell' if roll else 'mid')
            if v is not None:
                pnl[d] += v * pos['n'] - held; held = v * pos['n']
            if roll and v is not None: pos = None; held = 0.0
        if d in first and pos is None:
            p = opts.pick(C, d, 'P', S[d], dte, [m])
            if p is None: continue
            x, k = p; cost = opts.spread_value(C, d, 'P', x, k, [1], S[d], 'buy')
            mid = opts.spread_value(C, d, 'P', x, k, [1], S[d], 'mid')
            if not cost or cost <= 0 or mid is None: continue
            n = .003 * BOOK / cost; pnl[d] += (mid - cost) * n; held = mid * n
            pos = dict(x=x, k=k, n=n)
    return pnl

base = BOOK * (.85 * r.QQQ + .15 * r.IBIT).reindex(days).fillna(0)
H = {'IBIT 90% put': monthly_put(CI, px.IBIT, .9), 'QQQ 95% put': monthly_put(CQ, px.QQQ, .95),
     'smaller BTC (15 -> 10)': -BOOK * .05 * r.IBIT.reindex(days).fillna(0)}
both = ((r.IBIT < 0) & (r.QQQ < 0)).reindex(days)
print(f"days {days[0].date()} -> {days[-1].date()}: {len(days)}; both-fall days {both.sum()}, of them in rising regime {(both & rising).sum()}")
print(f"book P&L on both-fall days: rising {base[both & rising].sum():+.2f}, other {base[both & ~rising].sum():+.2f} (per $100)")
for k, h in H.items():
    m = h.groupby(days.to_period('M')).sum()
    print(f"  {k:24s} both-fall rising {h[both & rising].sum():+.2f} ({h[both & rising].sum() / -base[both & rising].sum() * 100:+.0f}% of book loss) | "
          f"both-fall other {h[both & ~rising].sum():+.2f} ({h[both & ~rising].sum() / -base[both & ~rising].sum() * 100:+.0f}%) | "
          f"all days {h.sum():+.2f} | worst 5 both-fall days covered {h[base[both].nsmallest(5).index].sum() / -base[both].nsmallest(5).sum() * 100:+.0f}% | "
          f"months positive {(m > 0).mean():.2f}")
