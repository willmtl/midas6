"""Who made the QQQ gap? Follow-up on gap_week_qqq.py (long QQQ next week if net gap count >= 0, |gap| > 0.25%).
Each QQQ gap day split by its source, 2021+:
  mega  = the 21 big names' weighted average gap (point-in-time N-PORT weights) > 2x the rest's average gap; broad = not
  single = one stock's weighted gap is > half of the QQQ gap (earnings-type); multi = not
  macro = SPY gapped the same way (> 0.25%) too; solo = QQQ only
Weekly net count per source; rule long next week if that net >= 0, else cash; OLS next week on the nets.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/gap_who.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.wheel_earn_weight import BIG, weights


def stats(r):   # as gap_week_qqq.stats (that module runs its study on import)
    r = r.dropna()
    eq = (1 + r).cumprod()
    return eq.iloc[-1] ** (52 / len(r)) - 1, r.mean() / r.std() * np.sqrt(52), (eq / eq.cummax().clip(lower=1) - 1).min()   # base 1: a first-week loss is a drawdown


def fmt(s):
    return f'{s[0]*100:5.1f}/{s[1]:5.2f}/{s[2]*100:6.1f}'

TH = 0.0025
gap = lambda b: b.adj_open / b.adj_close.shift() - 1
q, spy = data.bars('QQQ', start='2020-06-01'), data.bars('SPY', start='2020-06-01')
s = q.index
w = weights(s, BIG, 'nport', pit=True).shift()   # yesterday's weights
G = pd.DataFrame({k: gap(data.bars(k, start='2020-06-01')) for k in w.columns}).reindex(s).fillna(0)
gq, gs = gap(q), gap(spy).reindex(s)
mega = (w * G).sum(axis=1)
rest = gq - mega
macro = (np.sign(gs) == np.sign(gq)) & (gs.abs() > TH)
# the 21 names hold ~2/3 of the fund, so 'mega' vs 'broad' compares weight-scaled average gaps, not raw contributions
ws = w.sum(axis=1)
mega_avg, rest_avg = mega / ws, rest / (1 - ws)
single = (w * G).abs().max(axis=1) > 0.5 * gq.abs()   # one stock made half the gap (earnings-type)
src = {'all': gq.notna(), 'mega': mega_avg.abs() > 2 * rest_avg.abs(), 'broad': mega_avg.abs() <= 2 * rest_avg.abs(),
       'single': single, 'multi': ~single, 'macro': macro, 'solo': ~macro}
up, dn = gq > TH, gq < -TH
print(f'QQQ gap days 2021+: {(up | dn)["2021":].sum()}, share by source: '
      + ', '.join(f'{k} {((up | dn) & v)["2021":].sum() / (up | dn)["2021":].sum():.0%}' for k, v in src.items() if k != 'all'))
print(f'mean weight of the 21 names 2021+: {w["2021":].sum(axis=1).mean():.2f}')

W = pd.DataFrame({f'net_{k}': ((up & v).astype(int) - (dn & v).astype(int)).resample('W-FRI').sum() for k, v in src.items()})
W = W[W.index <= s[-1]]   # drop the running (partial) week, else the prior week's nxt is a partial week
W['ret'] = q.adj_close.resample('W-FRI').last().pct_change()
W['nxt'] = W.ret.shift(-1)
W = W['2021':].dropna(subset=['nxt'])
rows = []
for a, b in [('2021', '2023'), ('2024', '2026'), ('2021', '2026')]:
    x = W[a:b]
    r = {'era': f'{a}-{b}', 'B&H': fmt(stats(x.nxt))}
    for k in src:
        r[k] = fmt(stats(x.nxt.where(x[f'net_{k}'] >= 0, 0))) + f' in {(x[f"net_{k}"] >= 0).mean():.0%}'
    rows.append(r)
print('\nlong next week if net(source) >= 0: CAGR/Sharpe/DD, in = share of weeks in market')
print(pd.DataFrame(rows).to_string(index=False))

print('\nOLS next week % per 1 sd of each net, joint')
for a, b in [('2021', '2023'), ('2024', '2026'), ('2021', '2026')]:
    for pair in [('mega', 'broad'), ('single', 'multi'), ('macro', 'solo')]:
        x = W[a:b]
        X = np.column_stack([np.ones(len(x))] + [(x[f'net_{k}'] - x[f'net_{k}'].mean()) / x[f'net_{k}'].std() for k in pair])
        beta, res = np.linalg.lstsq(X, x.nxt.values * 100, rcond=None)[:2]
        se = np.sqrt(np.diag(res[0] / (len(x) - X.shape[1]) * np.linalg.inv(X.T @ X)))
        print(f'  {a}-{b} ' + '  '.join(f'{k} {beta[i+1]:+.2f} (t {beta[i+1]/se[i+1]:+.1f})' for i, k in enumerate(pair)))
