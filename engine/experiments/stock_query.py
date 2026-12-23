"""Do spikes in '<brand> stock' searches (people googling the stock) mark a bottom? And do 'near me' searches (people
heading to the store) pay? Each query kind vs spikes of no listed kind,
vs SPY, split by the stock's move in the 20 trading days before entry (fell hard = 'goes back up after'?), per period
(before 2016 = in-sample, 2016+ = out-of-sample), tails split. AVGO, KR and DG rows listed.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/stock_query.py"""
import contextlib
import io
import runpy

import numpy as np
import pandas as pd

from engine import data

with contextlib.redirect_stdout(io.StringIO()):
    S = runpy.run_path('engine/experiments/brand_trend_earnings.py')
R, spy, broken = S['R'].copy(), S['spy'], S['broken']
R['week'] = pd.to_datetime(R['week'])
R['period'] = np.where(R['week'] < '2016-01-01', 'before 2016', '2016+')
KINDS = {'stock query': r'\bstocks?\b|share price|\bshares\b',
         'near me': r'near me|nearby|closest|locations?\b',
         'store hours / open': r'\bhours\b|\bopen\b|\bclos(ed|ing)\b'}
for kind, rx in KINDS.items():
    R[kind] = R['query'].str.contains(rx, case=False)
R['other spikes'] = ~R[list(KINDS)].any(axis=1)

pre = {}
for tk, g in R.groupby('ticker'):
    px = pd.to_numeric(data.bars(tk, start=S['START'])['adj_close'])
    s = spy.reindex(px.index).ffill()
    for k, e in g.iterrows():
        i = px.index.searchsorted(e['week'] + pd.Timedelta(days=7))
        if 20 <= i < len(px) and not broken(px, i - 20, i):
            pre[k] = px.iloc[i] / px.iloc[i - 20] - s.iloc[i] / s.iloc[i - 20]
R['pre20'] = pd.Series(pre)
R['before entry'] = pd.cut(R['pre20'], [-np.inf, -.15, -.05, .05, np.inf],
                           labels=['fell > 15%', 'fell 5-15%', '-5..+5%', 'rose > 5%']).astype(str)


def stats(x):
    x = x.dropna()
    return {'n': len(x), 'median': x.median() * 100, 'mean ex top1%': x[x < x.quantile(.99)].mean() * 100,
            'win %': (x > 0).mean() * 100}


out = io.StringIO()
p = lambda *a: print(*a, file=out)
pd.set_option('display.width', 250)
for kind in KINDS:
    p(f"{R[kind].sum()} '{kind}' spikes of {len(R)}; examples: {R.loc[R[kind], 'query'].drop_duplicates().head(8).tolist()}")
p(f"{R['other spikes'].sum()} spikes of no listed kind\n")
for h in (5, 20, 60):
    t = {}
    for per in ('before 2016', '2016+'):
        d = R[R['period'] == per]
        for kind in ['other spikes', *KINDS]:
            t[f'{per} | {kind}'] = stats(d.loc[d[kind], f'ex{h}'])
            for b in ('fell > 15%', 'fell 5-15%', '-5..+5%', 'rose > 5%'):
                t[f'{per} | {kind}, {b}'] = stats(d.loc[d[kind] & (d['before entry'] == b), f'ex{h}'])
    p(f'{h} trading days after entry vs SPY, %'); p(pd.DataFrame(t).T.round(2).to_string(), '\n')
p('AVGO / Broadcom spikes:')
p(R[R['ticker'] == 'AVGO'][['week', 'query', 'growth', 'pre20', 'ex5', 'ex20', 'ex60']].round(3).to_string())
for tk in ('KR', 'DG'):
    p(f'\n{tk} spikes:')
    p(R[R['ticker'] == tk][['week', 'query', 'growth', 'pre20', 'ex5', 'ex20', 'ex60']].round(3).to_string())
open('engine/reports/stock_query.txt', 'w').write(out.getvalue())
print(out.getvalue())
# full near-me list, best 60d first, for checking wins vs losses by eye
nm = R[R['near me']].sort_values('ex60', ascending=False)[['ticker', 'brand', 'query', 'week', 'growth', 'period', 'pre20', 'ex5', 'ex20', 'ex60']]
nm['week'] = nm['week'].dt.date
for c in ('pre20', 'ex5', 'ex20', 'ex60'):
    nm[c] = (nm[c] * 100).round(1)
open('engine/reports/near_me_spikes.html', 'w').write(
    '<style>body{font-family:sans-serif}td,th{padding:2px 8px;text-align:right}td:nth-child(-n+4){text-align:left}</style>'
    f'<h3>"near me" spikes: {len(nm)}, % vs SPY after entry (pre20 = 20 days before), best 60d first</h3>'
    + nm.to_html(index=False, na_rep=''))
