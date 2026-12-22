"""Was the brand already searching up before its spike? Prior mentions (any list, any category, 1-4 weeks before)
and the stock move in the week before the spike week, vs SPY.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/pre_spike.py"""
import contextlib
import io
import runpy

import pandas as pd
import psycopg2

from engine import data

with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path('engine/experiments/brand_trend_earnings.py')
R, spy = g['R'], g['spy']
with psycopg2.connect('postgres://rotation:rotation@db:5432/sentiment') as c:
    seen = pd.read_sql("""select w.week, q.brand, w.list, w.value from google_trends_weekquery w
        join google_trends_querybrand q on q.query = w.query where q.brand <> ''""", c)
seen['week'] = pd.to_datetime(seen['week'])

rows = []
for _, e in R.iterrows():
    wk = pd.Timestamp(e['week'])
    prior = seen[(seen['brand'] == e['brand']) & (seen['week'] < wk) & (seen['week'] >= wk - pd.Timedelta(weeks=4))]
    b = data.bars(e['ticker'], start='2004-01-01')
    px, s = b['adj_close'], spy.reindex(b.index).ffill()
    i = b.index.searchsorted(wk) - 1   # last close before the spike week (week = its Sunday): the base for both windows
    if i < 6 or i + 65 >= len(px) or g['broken'](px, i - 5, i + 65):   # reused symbol / bad print
        continue
    ex = lambda a, z: (px.iloc[z] / px.iloc[a] - 1) - (s.iloc[z] / s.iloc[a] - 1)
    rows.append({'ticker': e['ticker'], 'week': wk.date(), 'query': e['query'], 'growth': e['growth'],
                 'prior weeks': prior['week'].nunique(), 'prior max rise %': prior.loc[prior['list'] == 'rising', 'value'].max(),
                 'week before': ex(i - 5, i), 'spike week': ex(i, i + 5), 'next 60d': ex(i + 5, i + 65)})
d = pd.DataFrame(rows)
d['seen before'] = d['prior weeks'] > 0
pd.set_option('display.width', 250)
for name, x in [('all spikes', d), ('breakout >=2500%', d[d['growth'] >= 2500])]:
    t = x.groupby('seen before')[['week before', 'spike week', 'next 60d']].agg(['median', 'mean'])
    t.insert(0, 'n', x.groupby('seen before').size())
    print(f'\n{name}: stock vs SPY %, by whether the brand was in a list 1-4 weeks before the spike')
    print(t.mul([1] + [100] * 6).round(1).to_string())
    print('week before > 0:', f"{(x['week before'] > 0).mean():.0%}", '| spike week > 0:', f"{(x['spike week'] > 0).mean():.0%}")
big = d.reindex(d['week before'].abs().sort_values(ascending=False).index).head(15)
print('\nbiggest week-before moves:')
print(big.assign(**{k: (big[k] * 100).round(1) for k in ('week before', 'spike week', 'next 60d')}).drop(columns='seen before').to_string(index=False))
