"""When does China beat the US? Monthly China minus SPY: eras, calendar month, and conditions known at the prior month-end.
China = SSE Composite in USD (price only, 1997+), FXI (2004-10+), ASHR (2013-11+). SPY dividend-adjusted, so SSE is short ~2%/yr.
  python -I engine/experiments/china_vs_us_when.py engine/.cache/sse"""
import json, sys
import numpy as np
import pandas as pd

P = sys.argv[1]


def yh(s):
    r = json.load(open(f'{P}/{s}.json'))['chart']['result'][0]; i = r['indicators']
    ix = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).normalize()
    x = pd.Series((i['adjclose'][0]['adjclose'] if 'adjclose' in i else i['quote'][0]['close']), ix).dropna(); return x[~x.index.duplicated(keep='last')]


F = {'SPY': 'SPY', 'FXI': 'FXI', 'ASHR': 'ASHR', 'SSE': '000001.SS', 'VEU': 'VEU', 'CNY': 'CNY=X', 'DXY': 'DX-YNYB', 'TNX': 'TNX', 'CU': 'HGF'}
import os
F['DXY'] = next(f for f in ('DXYNYB', 'DX-YNYB') if os.path.exists(f'{P}/{f}.json'))
L = pd.DataFrame({k: yh(v).resample('ME').last() for k, v in F.items()}).iloc[:-1]
print('starts', {k: str(L[k].first_valid_index().date()) for k in L}, 'to', L.index[-1].date())
L['CNY'] = L.CNY.where(L.CNY.between(5, 9)); L['SSEUSD'] = L.SSE / L.CNY.bfill()
R = L[['SPY', 'FXI', 'ASHR', 'SSEUSD', 'VEU']].pct_change(fill_method=None)
D = pd.DataFrame({k: R[k] - R.SPY for k in ('SSEUSD', 'FXI', 'ASHR')})
print('\n=== calendar years: SPY / SSE in USD / FXI %, * = China (SSE) ahead')
y = L[['SPY', 'SSEUSD', 'FXI']].resample('YE').last().pct_change(fill_method=None) * 100
for t, r in y['1998':].iterrows(): print(t.year, f'{r.SPY:+.0f} / {r.SSEUSD:+.0f} / {r.FXI:+.0f}', '*' if r.SSEUSD > r.SPY else '', end='   ')
print('\n\n=== long runs: total return %')
for a, b in (('1999-12', '2005-06'), ('2005-06', '2007-10'), ('2007-10', '2008-10'), ('2008-10', '2009-07'), ('2009-07', '2014-06'), ('2014-06', '2015-05'), ('2015-05', '2018-12'), ('2018-12', '2021-01'), ('2021-01', '2024-01'), ('2024-01', '2025-09'), ('2025-09', '2026-11')):
    q = lambda k: (L[k][b].iloc[0] / L[k][a].iloc[0] - 1) * 100; print(a, b, {k: round(float(q(k))) for k in ('SPY', 'SSEUSD', 'FXI') if q(k) == q(k)})


def d1(x):
    x = x.dropna(); return f'{x.mean() * 100:+5.2f}% ahead {(x > 0).mean() * 100:3.0f}% n{len(x):3d} t{x.mean() / x.std() * len(x) ** .5:+4.1f}' if len(x) > 5 else 'n/a'


print('\n=== month of year, China minus SPY  SSE [to 2014 | 2015+]   FXI [to 2014 | 2015+]')
for m in range(1, 13): print(f'{m:2d}', '   '.join(f"{d1(D[k][:'2014'][D[k][:'2014'].index.month == m])} | {d1(D[k]['2015':][D[k]['2015':].index.month == m])}" for k in ('SSEUSD', 'FXI')))
ch = lambda k, n: L[k].pct_change(n, fill_method=None)
cond = {'dollar down 6m': ch('DXY', 6) < 0, 'dollar down 12m': ch('DXY', 12) < 0, 'US 10y yield down 6m': L.TNX.diff(6) < 0, 'copper up 6m': ch('CU', 6) > 0, 'yuan up 6m': ch('CNY', 6) < 0,
        'SPY down 12m': ch('SPY', 12) < 0, 'SPY below 10m avg': L.SPY < L.SPY.rolling(10).mean(), 'China (SSE) up 12m': ch('SSE', 12) > 0, 'SSE above 10m avg': L.SSE > L.SSE.rolling(10).mean(),
        'China ahead of SPY 3m': ch('SSEUSD', 3) > ch('SPY', 3), 'China ahead of SPY 12m': ch('SSEUSD', 12) > ch('SPY', 12), 'China lagged SPY > 30 pts over 3y': ch('SSEUSD', 36) - ch('SPY', 36) < -.3,
        'VEU ahead of SPY 12m': ch('VEU', 12) > ch('SPY', 12), 'SSE > 25% below 3y high': L.SSE / L.SSE.rolling(36).max() < .75}
valid = {k: v for k, v in cond.items()}
base = {'dollar down 6m': 'DXY', 'copper up 6m': 'CU'}
print('\n=== conditions at month-end -> NEXT month China minus SPY: yes vs no, t of the gap  [to 2014 | 2015+]')
cnt = 0
for k, c in cond.items():
    print(k, f'(now: {"yes" if c.iloc[-1] else "no"})')
    for a in ('SSEUSD', 'FXI', 'ASHR'):
        o = []
        for w in (slice(None, '2014'), slice('2015', None)):
            n = D[a].shift(-1)[w]; ok = L.index.to_series()[w].ge(pd.Timestamp('2008-03-31' if 'VEU' in k else '2001-12-31')); u, v = n[c[w] & ok].dropna(), n[~c[w] & ok].dropna()
            if len(u) < 12 or len(v) < 12: o.append('n/a'.ljust(58)); continue
            t = (u.mean() - v.mean()) / (u.var() / len(u) + v.var() / len(v)) ** .5; cnt += 1
            o.append(f'yes {u.mean() * 100:+.2f}% ahead {(u > 0).mean() * 100:3.0f}% n{len(u):3d} / no {v.mean() * 100:+.2f}% n{len(v):3d} t{t:+.1f}')
        print(f'   {a:7s}', ' | '.join(o))
print('gap tests', cnt)
print('\n=== same-month: China minus SPY when the dollar falls / rises that month (not a forecast)')
for a in ('SSEUSD', 'FXI'):
    for w in (slice(None, '2014'), slice('2015', None)): q = L.DXY.pct_change(fill_method=None)[w]; print(a, w.start or '..2014', 'dollar down', d1(D[a][w][q < 0]), '| up', d1(D[a][w][q > 0]))
print('\nannualised average gap', {k: {w: round(float(D[k][a:b].mean() * 1200), 1) for w, a, b in (('to 2014', None, '2014'), ('2015+', '2015', None))} for k in D})
