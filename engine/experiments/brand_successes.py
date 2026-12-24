"""What do the brand-spike successes (60d and 180d vs SPY >= +20%) have in common?
Each trait: share of its events that are successes AND failures (<= -20%): a trait that only adds volatility raises
both. Split by period (before 2016 / 2016+) so a trait must hold in both halves.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/brand_successes.py"""
import os
import contextlib
import io
import re
import runpy

import numpy as np
import pandas as pd
import psycopg2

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
                    px.iloc[a:i + 1].pct_change().std() if i - a >= 40 else np.nan, px.iloc[i],
                    px.iloc[i + 180] / px.iloc[i] - s.iloc[i + 180] / s.iloc[i]   # same bad-print/pause filter as 60d
                    if i + 180 < len(px) and not S['broken'](px, i, i + 180) else np.nan))
pre = pd.DataFrame(pre, columns=['k', 'mom60', 'vol60', 'price', 'ex180']).set_index('k')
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
for h in (60, 180):
    x = R[f'ex{h}']
    R[f'success{h}'], R[f'failure{h}'] = (x >= .2).where(x.notna()), (x <= -.2).where(x.notna())
R['success'] = R['success60'].astype(bool)

# why people searched: queue successes, failures and 1,000 random others for the sentiment `spike_why` command
# (Trends related queries + Haiku reason); reasons already labeled become a trait below
R['grp'] = np.where(R['success'], 'success', np.where(R['failure60'] == 1, 'failure', 'middle'))
q = pd.concat([R[R['grp'] != 'middle'], R[R['grp'] == 'middle'].sample(1000, random_state=0)])
with psycopg2.connect('postgres://rotation:rotation@db:5432/sentiment') as c, c.cursor() as cur:
    cur.executemany("""insert into google_trends_spikewhy (query, week, brand, grp, reason, why) values (%s, %s, %s, %s, '', '')
                       on conflict (query, week) do nothing""", q[['query', 'week', 'brand', 'grp']].astype(str).values.tolist())
    why = pd.read_sql("select query, week, reason, why from google_trends_spikewhy where reason <> ''", c, parse_dates=['week'])
R = R.merge(why, on=['query', 'week'], how='left').fillna({'reason': 'not asked', 'why': ''})


def table(col, d=R, min_n=30):
    g = d.groupby(col).agg(n=('ex60', 'size'), n180=('ex180', 'count'))
    for h in (60, 180):
        a = d.groupby(col)
        g[f'succ {h}d %'], g[f'fail {h}d %'], g[f'med {h}d %'] = a[f'success{h}'].mean(), a[f'failure{h}'].mean(), a[f'ex{h}'].median()
        for p in ('before 2016', '2016+'):
            b = d[d['period'] == p].groupby(col)
            g[f'edge {h}d {p}'] = b[f'success{h}'].mean() - b[f'failure{h}'].mean()
    g = g[g['n'] >= min_n]
    g.iloc[:, 2:] *= 100
    return g.round(1)


pd.set_option('display.width', 250, 'display.max_columns', 30, 'display.max_colwidth', 120)
out = io.StringIO()
p = lambda *a: print(*a, file=out)
for h in (60, 180):
    p(f'{R[f"ex{h}"].notna().sum()} events with {h}d data: successes (vs SPY >= +20%) {R[f"success{h}"].mean():.1%}, '
      f'failures (<= -20%) {R[f"failure{h}"].mean():.1%}, median {R[f"ex{h}"].median():+.1%}')
p('edge = success % - failure % in each period; a real trait is positive in both periods. reason: rows queued but\n'
  'not yet labeled count as "not asked" (the sample over-weights successes and failures: compare edge, not n).\n')
for col in ['period', 'growth band', 'category', 'momentum 60d before', 'volatility 60d before', 'price at entry',
            'brands on ticker', 'next EPS (hindsight)', 'reason']:
    p(table(col).sort_values('edge 60d 2016+', ascending=False).to_string(), '\n')

words = R.assign(word=R['query'].str.lower().map(lambda q: sorted(set(re.findall(r'[a-z]{3,}', q))))).explode('word')
w = table('word', words, 60)
p('query words (n >= 60), best edge in both periods:')
p(w[(w['edge 60d before 2016'] > 0) & (w['edge 60d 2016+'] > 0)].sort_values('edge 60d 2016+', ascending=False).head(25).to_string(), '\n')
p('query words, worst edge in both periods:')
p(w[(w['edge 60d before 2016'] < 0) & (w['edge 60d 2016+'] < 0)].sort_values('edge 60d 2016+').head(25).to_string(), '\n')

top = R[R['success']]
p('successes by ticker (top 20 by count): one name repeating is luck, not a pattern')
p(top['ticker'].value_counts().head(20).to_string(), '\n')
p('top 1% successes:')
p(R.nlargest(len(R) // 100, 'ex60')[['week', 'ticker', 'brand', 'query', 'growth', 'category', 'price', 'mom60', 'vol60', 'ex60', 'ex180', 'reason', 'why']]
  .assign(week=lambda d: d['week'].dt.date).round(3).to_string(index=False))
_tmp = str('engine/reports/brand_successes.txt') + ".tmp"
open(_tmp, 'w').write(out.getvalue())
os.replace(_tmp, 'engine/reports/brand_successes.txt')
print(out.getvalue())
