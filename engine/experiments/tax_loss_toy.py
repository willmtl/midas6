"""Tax-loss selling and the turn of the year (Reinganum 1983, JFE; Grinblatt & Moskowitz 2004, JFE "Predicting stock price
movements from past returns: the role of consistency and tax-loss selling"): year-to-date losers are sold into late
December and rebound in early January. Top 500 stocks by dollar volume (xs_batch4.py universe, chosen each January).
Each year: YTD return to the first session on/after Dec 15 -> quintiles. Windows: Dec 15 -> last December session
(selling pressure) and last December session -> last session of mid-January (Jan 15) and of January (rebound).
Mean return of the loser quintile minus the winner quintile and minus the equal-weight universe, per year and pooled.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/tax_loss_toy.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices


def members(year):   # same as volume_batch.py
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:500]]


rows = []
for y in range(2017, 2026):
    for tk in members(y):
        try:
            c = prices(tk, y - 1).adj_close
        except Exception:
            continue
        c = c[f'{y - 1}-12-01':f'{y + 1}-01-31']
        try:
            p0 = c[:f'{y - 1}-12-31'].iloc[-1]
            d15 = c[f'{y}-12-15':].index[0]
            de = c[:f'{y}-12-31'].index[-1]
            rows.append(dict(y=y, tk=tk, ytd=c[d15] / p0 - 1, dec=c[de] / c[d15] - 1,
                             jan15=c[:f'{y + 1}-01-15'].iloc[-1] / c[de] - 1, jan=c[:f'{y + 1}-01-31'].iloc[-1] / c[de] - 1))
        except (IndexError, KeyError):
            continue
T = pd.DataFrame(rows).dropna()
T['q'] = T.groupby('y').ytd.transform(lambda s: pd.qcut(s, 5, labels=False))
print("loser quintile (Q1) vs winner quintile (Q5) and equal weight, mean % per year")
print(f"{'year':5s} {'n':>4s} {'Q1 ytd':>7s} | " + ' | '.join(f"{w}: Q1-Q5  Q1-EW" for w in ('dec', 'jan15', 'jan')))
res = []
for y, g in T.groupby('y'):
    o = {'y': y}
    for w in ('dec', 'jan15', 'jan'):
        q1, q5, ew = g[w][g.q == 0].mean(), g[w][g.q == 4].mean(), g[w].mean()
        o[w + '_15'], o[w + '_ew'] = q1 - q5, q1 - ew
    res.append(o)
    print(f"{y:5d} {len(g):4d} {g.ytd[g.q == 0].mean() * 100:+6.1f}% | " + ' | '.join(f"{o[w + '_15'] * 100:+6.2f} {o[w + '_ew'] * 100:+6.2f}" for w in ('dec', 'jan15', 'jan')))
R = pd.DataFrame(res).set_index('y')
print("mean (t over years) " + ' | '.join(f"{c} {R[c].mean() * 100:+.2f}% t {R[c].mean() / R[c].std() * len(R) ** .5:+.1f}" for c in R.columns))
