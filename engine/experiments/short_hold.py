"""Do brand spikes pay over 10-20 trading days? vs SPY, tails split, per period (before 2016 = in-sample, 2016+ =
out-of-sample), against the same names on random Mondays (baseline). Groups: growth band, category, reason.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/short_hold.py"""
import contextlib
import io
import runpy

import numpy as np
import pandas as pd
import psycopg2

with contextlib.redirect_stdout(io.StringIO()):
    S = runpy.run_path('engine/experiments/brand_trend_earnings.py')
R, B, H = S['R'].copy(), S['B'], S['H']
R['week'] = pd.to_datetime(R['week'])
R['period'] = np.where(R['week'] < '2016-01-01', 'before 2016', '2016+')
R['growth band'] = pd.cut(R['growth'], [0, 250, 1000, 2500, np.inf], right=False,
                          labels=['<250%', '250-1000%', '1000-2500%', '>=2500%']).astype(str)
with psycopg2.connect('postgres://rotation:rotation@db:5432/sentiment') as c:
    why = pd.read_sql("select query, week, reason from google_trends_spikewhy where reason <> ''", c, parse_dates=['week'])
R = R.merge(why, on=['query', 'week'], how='left').fillna({'reason': 'not asked'})


def stats(x):
    x = x.dropna()
    return {'n': len(x), 'median': x.median() * 100, 'mean ex top1%': x[x < x.quantile(.99)].mean() * 100,
            'win %': (x > 0).mean() * 100}


out = io.StringIO()
p = lambda *a: print(*a, file=out)
pd.set_option('display.width', 250)
for h in (5, 10, 20, 40, 60):
    if f'ex{h}' not in R:
        continue
    t = {'baseline (same names, random Mondays)': stats(B[f'ex{h}']), 'all spikes': stats(R[f'ex{h}'])}
    for per in ('before 2016', '2016+'):
        t[f'spikes {per}'] = stats(R.loc[R['period'] == per, f'ex{h}'])
    p(f'{h} trading days vs SPY, %'); p(pd.DataFrame(t).T.round(2).to_string(), '\n')

# a group counts only if median AND mean-ex-top-1% are > 0 in BOTH periods (n >= 50 each)
for h in (10, 20):
    rows = []
    for col in ('growth band', 'category', 'reason'):
        for v, g in R.groupby(col):
            a, b = stats(g.loc[g['period'] == 'before 2016', f'ex{h}']), stats(g.loc[g['period'] == '2016+', f'ex{h}'])
            if min(a['n'], b['n']) >= 50:
                rows.append({'group': f'{col}={v}', 'n old': a['n'], 'med old': a['median'], 'mean old': a['mean ex top1%'],
                             'n new': b['n'], 'med new': b['median'], 'mean new': b['mean ex top1%'], 'win new': b['win %']})
    g = pd.DataFrame(rows)
    ok = g[(g[['med old', 'mean old', 'med new', 'mean new']] > 0).all(axis=1)]
    p(f'{h}d groups positive (median and mean ex top 1%) in both periods: {len(ok)} of {len(g)} tested')
    p(ok.round(2).to_string(index=False) if len(ok) else '(none)', '\n')
    p(f'{h}d best 2016+ medians (any sign before 2016):')
    p(g.nlargest(8, 'med new').round(2).to_string(index=False), '\n')

# rose in the first 5 days: does it keep rising? continuation = day 5 close -> day 10 / day 20 close, vs SPY
# (tradable: buy after seeing the 5-day move)
from engine import data
cont = []
for tk, g in R.groupby('ticker'):
    px = pd.to_numeric(data.bars(tk, start=S['START'])['adj_close'])
    s = S['spy'].reindex(px.index).ffill()
    for k, e in g.iterrows():
        i = px.index.searchsorted(e['week'] + pd.Timedelta(days=7))
        if i + 20 < len(px) and not S['broken'](px, i, i + 20):
            cont.append((k, *(px.iloc[i + h] / px.iloc[i + 5] - s.iloc[i + h] / s.iloc[i + 5] for h in (10, 20))))
C = R.join(pd.DataFrame(cont, columns=['k', 'd5->10', 'd5->20']).set_index('k'), how='inner')
C['first 5d'] = pd.cut(C['ex5'], [-np.inf, -.05, 0, .05, np.inf], labels=['<= -5%', '-5..0%', '0..+5%', '> +5%'])
for per, d in [('all', C), ('before 2016', C[C['period'] == 'before 2016']), ('2016+', C[C['period'] == '2016+'])]:
    t = {f'{b} | {col}': stats(g[col]) for b, g in d.groupby('first 5d', observed=True) for col in ('d5->10', 'd5->20')}
    p(f'continuation after the first 5 days, {per} (vs SPY, %)'); p(pd.DataFrame(t).T.round(2).to_string(), '\n')
open('engine/reports/short_hold.txt', 'w').write(out.getvalue())
print(out.getvalue())
