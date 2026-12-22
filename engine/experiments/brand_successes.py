"""What do the brand-spike successes (60d vs SPY >= +20%) have in common?
Each trait: share of its events that are successes AND failures (<= -20%): a trait that only adds volatility raises
both. Split by period (before 2016 / 2016+) so a trait must hold in both halves.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/brand_successes.py"""
import contextlib
import io
import re
import runpy

import numpy as np
import pandas as pd

from engine import data

with contextlib.redirect_stdout(io.StringIO()):
    S = runpy.run_path('engine/experiments/brand_trend_earnings.py')
R, spy = S['R'].dropna(subset=['ex60']).copy(), S['spy']
R['week'] = pd.to_datetime(R['week'])

# before entry: 60d return vs SPY, 60d daily volatility, price (what a trader sees at entry)
pre = []
for tk, g in R.groupby('ticker'):
    px = pd.to_numeric(data.bars(tk, start=S['START'])['adj_close'])
    s = spy.reindex(px.index).ffill()
    for k, w in g['week'].items():
        i = px.index.searchsorted(w + pd.Timedelta(days=7))
        a = max(i - 60, 0)
        pre.append((k, px.iloc[i] / px.iloc[a] - s.iloc[i] / s.iloc[a] if i - a >= 40 else np.nan,
                    px.iloc[a:i + 1].pct_change().std() if i - a >= 40 else np.nan, px.iloc[i]))
pre = pd.DataFrame(pre, columns=['k', 'mom60', 'vol60', 'price']).set_index('k')
R = R.join(pre)

R['period'] = np.where(R['week'] < '2016-01-01', 'before 2016', '2016+')
R['growth band'] = pd.cut(R['growth'], [0, 250, 1000, 2500, np.inf], right=False,
                          labels=['<250%', '250-1000%', '1000-2500%', '>=2500% (breakout)']).astype(str)
R['momentum 60d before'] = pd.qcut(R['mom60'], 5, labels=['Q1 worst', 'Q2', 'Q3', 'Q4', 'Q5 best']).astype(str)
R['volatility 60d before'] = pd.qcut(R['vol60'], 5, labels=['Q1 calmest', 'Q2', 'Q3', 'Q4', 'Q5 wildest']).astype(str)
R['price at entry'] = pd.cut(R['price'], [0, 5, 20, 100, np.inf], labels=['<$5', '$5-20', '$20-100', '>$100']).astype(str)
n_brands = R.groupby('ticker')['brand'].nunique()   # many brands on one ticker = conglomerate, one = pure play
R['brands on ticker'] = R['ticker'].map(lambda t: '1 (pure play)' if n_brands[t] == 1 else '2-5' if n_brands[t] <= 5 else '6+ (conglomerate)')
R['next EPS (hindsight)'] = R['beat'].map({1.0: 'beat', 0.0: 'miss'}).fillna('none')
R['success'], R['failure'] = R['ex60'] >= .2, R['ex60'] <= -.2


def table(col, d=R, min_n=30):
    g = d.groupby(col).agg(n=('ex60', 'size'), succ=('success', 'mean'), fail=('failure', 'mean'), med=('ex60', 'median'))
    for p in ('before 2016', '2016+'):
        h = d[d['period'] == p].groupby(col)
        g[f'edge {p}'] = h['success'].mean() - h['failure'].mean()
    g = g[g['n'] >= min_n]
    g[['succ', 'fail', 'med', 'edge before 2016', 'edge 2016+']] *= 100
    return g.rename(columns={'succ': 'success %', 'fail': 'failure %', 'med': '60d median %'}).round(1)


out = io.StringIO()
p = lambda *a: print(*a, file=out)
p(f'{len(R)} events with 60d data; successes (60d vs SPY >= +20%) {R["success"].mean():.1%}, failures (<= -20%) '
  f'{R["failure"].mean():.1%}. edge = success % - failure % in each period; a real trait is positive in both.\n')
for col in ['period', 'growth band', 'category', 'momentum 60d before', 'volatility 60d before', 'price at entry',
            'brands on ticker', 'next EPS (hindsight)']:
    p(table(col).sort_values('edge 2016+', ascending=False).to_string(), '\n')

words = R.assign(word=R['query'].str.lower().map(lambda q: sorted(set(re.findall(r'[a-z]{3,}', q))))).explode('word')
w = table('word', words, 60)
p('query words (n >= 60), best edge in both periods:')
p(w[(w['edge before 2016'] > 0) & (w['edge 2016+'] > 0)].sort_values('edge 2016+', ascending=False).head(25).to_string(), '\n')
p('query words, worst edge in both periods:')
p(w[(w['edge before 2016'] < 0) & (w['edge 2016+'] < 0)].sort_values('edge 2016+').head(25).to_string(), '\n')

top = R[R['success']]
p('successes by ticker (top 20 by count): one name repeating is luck, not a pattern')
p(top['ticker'].value_counts().head(20).to_string(), '\n')
p('top 1% successes:')
p(R.nlargest(len(R) // 100, 'ex60')[['week', 'ticker', 'brand', 'query', 'growth', 'category', 'price', 'mom60', 'vol60', 'ex60']]
  .assign(week=lambda d: d['week'].dt.date).round(3).to_string(index=False))
open('engine/reports/brand_successes.txt', 'w').write(out.getvalue())
print(out.getvalue())
