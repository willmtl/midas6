"""Buy on the spike DAY instead of the Monday after the spike week. The spike day = the day of the spiking query's
highest daily Trends interest inside its spike week (daily series fetched by the sentiment `spike_day` command).
Entries: close of the spike day (best case: needs a same-day signal), close of the next trading day (Trends daily is
1-2 days late, so this is the realistic best), Monday after the week (the weekly list, as in brand_trend_earnings).
First run queues every event; run `spike_day` in sentiment, then run this again.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/spike_day_entry.py"""
import os
import contextlib
import io
import runpy

import numpy as np
import pandas as pd
import psycopg2

from engine import data

with contextlib.redirect_stdout(io.StringIO()):
    S = runpy.run_path('engine/experiments/brand_trend_earnings.py')
R, spy, broken = S['R'].copy(), S['spy'], S['broken']
R['week'] = pd.to_datetime(R['week'])

with psycopg2.connect('postgres://rotation:rotation@db:5432/sentiment') as c, c.cursor() as cur:
    cur.executemany("insert into google_trends_spikeday (query, week) values (%s, %s) on conflict (query, week) do nothing",
                    R[['query', 'week']].astype(str).values.tolist())
    D = pd.read_sql("select query, week, daily from google_trends_spikeday where daily is not null", c, parse_dates=['week'])
print(f'{len(R)} events, {len(D)} with daily interest')
if D.empty:
    raise SystemExit('nothing fetched yet: run spike_day in sentiment, then this again')


def spike_day(d, week):
    s = pd.Series(d, dtype=float)
    s.index = pd.to_datetime(s.index)
    s = s[(s.index >= week) & (s.index < week + pd.Timedelta(days=7))]
    return s.idxmax() if len(s) and s.max() > 0 else pd.NaT


D['day'] = [spike_day(d, w) for d, w in zip(D['daily'], D['week'])]
R = R.merge(D[['query', 'week', 'day']], on=['query', 'week']).dropna(subset=['day'])


def ex(px, s, i, h=60):
    return px.iloc[i + h] / px.iloc[i] - s.iloc[i + h] / s.iloc[i] if i + h < len(px) and not broken(px, i, i + h) else np.nan


rows = []
for tk, g in R.groupby('ticker'):
    px = pd.to_numeric(data.bars(tk, start=S['START'])['adj_close'])
    s = spy.reindex(px.index).ffill()
    for k, e in g.iterrows():
        i0 = px.index.searchsorted(e['day'])            # spike day, or the next trading day if it fell on a weekend
        iw = px.index.searchsorted(e['week'] + pd.Timedelta(days=7))
        if iw >= len(px):
            continue
        rows.append({'k': k, 'weekday': e['day'].day_name()[:3], 'run-up spike day -> Monday': px.iloc[iw] / px.iloc[i0] - s.iloc[iw] / s.iloc[i0],
                     'spike day close': ex(px, s, i0), 'next day close': ex(px, s, i0 + 1), 'Monday after week': ex(px, s, iw)})
X = R.join(pd.DataFrame(rows).set_index('k'), how='inner')
X['period'] = np.where(X['week'] < '2016-01-01', 'before 2016', '2016+')
X['breakout'] = X['growth'] >= 2500

out = io.StringIO()
p = lambda *a: print(*a, file=out)
p(f'{len(X)} events with a spike day. Spike weekday: {X["weekday"].value_counts().to_dict()}\n')
p('60 trading days vs SPY, %. mean ex top 1% = mean without the best 1% (no-average rule: tails split).')
cols = ['spike day close', 'next day close', 'Monday after week']
for name, d in [('all', X), ('before 2016', X[X['period'] == 'before 2016']), ('2016+', X[X['period'] == '2016+']),
                ('breakout >= 2500%', X[X['breakout']])]:
    t = {}
    for col in cols:
        x = d[col].dropna()
        t[col] = {'n': len(x), 'median': x.median() * 100, 'mean': x.mean() * 100,
                  'mean ex top 1%': x[x < x.quantile(.99)].mean() * 100, 'win %': (x > 0).mean() * 100,
                  '>= +20% %': (x >= .2).mean() * 100, '<= -20% %': (x <= -.2).mean() * 100}
    p(name)
    p(pd.DataFrame(t).T.round(2).to_string(), '\n')
r = X['run-up spike day -> Monday'].dropna()
p(f'stock vs SPY from spike-day close to the Monday entry: median {r.median():+.2%}, mean {r.mean():+.2%}, '
  f'up {(r > 0).mean():.0%} (n {len(r)})')
_tmp = str('engine/reports/spike_day_entry.txt') + ".tmp"
open(_tmp, 'w').write(out.getvalue())
os.replace(_tmp, 'engine/reports/spike_day_entry.txt')
print(out.getvalue())
