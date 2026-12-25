"""How US stocks (SPY), Chinese stocks (ASHR mainland, FXI / MCHI offshore, SSE index) and the world ex-US (VEU) relate:
correlation by era, who leads whom, behaviour in sell-offs, how much of VEU is China, mixes, and rotation. USD,
dividend-adjusted, weekly (Friday) or monthly to blunt time zones. Halves: to 2014, 2015+.
  python -I engine/experiments/us_china_veu.py engine/.cache/sse"""
import json, sys
import numpy as np
import pandas as pd

P = sys.argv[1]; rng = np.random.default_rng(4)


def yh(s):
    r = json.load(open(f'{P}/{s}.json'))['chart']['result'][0]
    ix = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).normalize()
    x = pd.Series(r['indicators']['adjclose'][0]['adjclose'], ix).dropna(); return x[~x.index.duplicated(keep='last')]


D = {k: yh(k) for k in ('SPY', 'VEU', 'EFA', 'EEM', 'EMXC', 'ASHR', 'FXI', 'MCHI')}; D['SSE'] = yh('000001.SS')
X = pd.DataFrame({k: v.resample('W-FRI').last() for k, v in D.items()}); W = X.pct_change(fill_method=None).iloc[1:-1]
Mo = pd.DataFrame({k: v.resample('ME').last() for k, v in D.items()}).iloc[:-1]; M = Mo.pct_change(fill_method=None)
print('starts', {k: str(v.index[0].date()) for k, v in D.items()})


def st(x, k=12):
    x = x.dropna(); e = (1 + x).cumprod(); return f"{(e.iloc[-1] ** (k / len(x)) - 1) * 100:+5.1f}% Sh {x.mean() / x.std() * k ** .5:5.2f} DD {(e / e.cummax().clip(lower=1) - 1).min() * 100:4.0f}%"


print('\n=== 1. return, monthly data  [2007-04..2014 | 2015+]')
for k in ('SPY', 'VEU', 'EEM', 'FXI', 'MCHI', 'ASHR'): print(f'{k:5s}', st(M[k]['2007-04':'2014']) if len(M[k]['2007-04':'2014'].dropna()) > 60 else 'n/a'.ljust(28), '|', st(M[k]['2015':]))
print('years 2015+ %'); print((Mo[['SPY', 'VEU', 'ASHR', 'FXI', 'MCHI']].resample('YE').last().pct_change(fill_method=None) * 100)['2015':].round(0).astype(int).set_axis(range(2015, 2027)).T.to_string())

print('\n=== 2. weekly correlation by era')
prs = [('SPY', 'VEU'), ('SPY', 'FXI'), ('SPY', 'MCHI'), ('SPY', 'ASHR'), ('SPY', 'SSE'), ('VEU', 'FXI'), ('VEU', 'MCHI'), ('VEU', 'ASHR'), ('VEU', 'SSE'), ('ASHR', 'FXI')]
er = [('2007', '2010'), ('2011', '2014'), ('2015', '2018'), ('2019', '2022'), ('2023', '2026')]
print(pd.DataFrame({f'{a}-{b[2:]}': {f'{p}/{q}': (W[p][a:b].corr(W[q][a:b]) if W[[p, q]][a:b].dropna().shape[0] > 80 else np.nan) for p, q in prs} for a, b in er}).round(2).to_string())

print('\n=== 3. sell-offs: average week when SPY falls > 3%, and when China falls > 5%, 2015+')
w = W['2015':]
for lab, m in (('SPY < -3%', w.SPY < -.03), ('SPY > +3%', w.SPY > .03), ('FXI < -5%', w.FXI < -.05), ('ASHR < -5%', w.ASHR < -.05)): print(f'{lab:11s} n{int(m.sum()):3d}', (w[m][['SPY', 'VEU', 'EFA', 'ASHR', 'FXI', 'MCHI', 'SSE']].mean() * 100).round(1).to_dict())
for a, b in (('2015', '2018'), ('2019', '2022'), ('2023', '2026')): q = w[a:b]; print(a, b, 'beta to SPY', {k: round(q[k].cov(q.SPY) / q.SPY.var(), 2) for k in ('VEU', 'ASHR', 'FXI', 'MCHI')})

print('\n=== 4. who leads: this period -> next period correlation, (t)  [to 2014 | 2015+]')
def ll(R, p, q, w_):
    j = pd.DataFrame({'a': R[p], 'b': R[q].shift(-1), 'own': R[q]}).dropna().loc[w_]
    if len(j) < 40: return '    n/a     '
    r = j.a.corr(j.b); return f'{r:+.2f} ({r * ((len(j) - 2) / (1 - r * r)) ** .5:+.1f})'
for lab, R in (('week', W), ('month', M)):
    for p, q in (('SPY', 'FXI'), ('SPY', 'ASHR'), ('SPY', 'SSE'), ('SPY', 'VEU'), ('FXI', 'SPY'), ('ASHR', 'SPY'), ('SSE', 'SPY'), ('SSE', 'VEU'), ('FXI', 'VEU'), ('VEU', 'SPY'), ('VEU', 'FXI')): print(f'{lab:6s}{p:>5s} -> {q:5s}', ll(R, p, q, slice(None, '2014')), '|', ll(R, p, q, slice('2015', None)))

print('\n=== 5. what drives VEU: weekly regression on SPY, China (MCHI), and what is left')
for a, b in (('2012', '2014'), ('2015', '2018'), ('2019', '2022'), ('2023', '2026')):
    q = W[['VEU', 'SPY', 'MCHI']][a:b].dropna(); A = np.c_[np.ones(len(q)), q.SPY, q.MCHI]; be, *_ = np.linalg.lstsq(A, q.VEU, rcond=None); f = lambda B: 1 - ((q.VEU - B @ np.linalg.lstsq(B, q.VEU, rcond=None)[0]) ** 2).sum() / ((q.VEU - q.VEU.mean()) ** 2).sum()
    print(f'{a}-{b}: VEU = {be[1]:.2f} SPY + {be[2]:.2f} MCHI; R2 SPY only {f(A[:, :2]):.2f}, + China {f(A):.2f}; unexplained {be[0] * 5200:+.1f}%/yr')

print('\n=== 6. fixed mixes, rebalanced monthly  [2007-04..2014 | 2015+]')
for lab, wt in (('100 SPY', {'SPY': 1}), ('80 SPY 20 VEU', {'SPY': .8, 'VEU': .2}), ('60 SPY 40 VEU', {'SPY': .6, 'VEU': .4}), ('90 SPY 10 FXI', {'SPY': .9, 'FXI': .1}), ('80 SPY 20 FXI', {'SPY': .8, 'FXI': .2}), ('90 SPY 10 ASHR', {'SPY': .9, 'ASHR': .1}), ('90 VEU 10 FXI', {'VEU': .9, 'FXI': .1}), ('100 VEU', {'VEU': 1})):
    x = sum(M[k] * v for k, v in wt.items()); print(f'{lab:16s}', st(x['2007-04':'2014']) if x['2007-04':'2014'].notna().sum() > 60 else 'n/a'.ljust(28), '|', st(x['2015':]))

print('\n=== 7. rotation: hold the strongest by past return, monthly, 5 bp a side  [2008-06..2014 | 2015+]; p = 2015+ vs random timing')
def rot(names, n, cash=False):
    s = Mo[names].pct_change(n, fill_method=None); b = s.dropna().idxmax(axis=1); w_ = pd.get_dummies(b).reindex(columns=names, fill_value=0).astype(float)
    if cash: w_ = w_.mul((s.max(axis=1).reindex(w_.index) > 0).astype(float), axis=0)
    w1 = w_.shift(1); return (w1 * M[names]).sum(axis=1).where(w1.notna().all(axis=1)) - w1.diff().abs().sum(axis=1) * 5e-4, w1
for names in (['SPY', 'VEU'], ['SPY', 'FXI'], ['VEU', 'FXI'], ['SPY', 'VEU', 'FXI']):
    for n in (1, 3, 6, 12):
        for cash in (False, True):
            x, w1 = rot(names, n, cash); a = w1['2015':].values; z = M[names]['2015':].values; real = (a * z).sum(1); f = lambda y: y.mean() / y.std()
            p = np.mean([f((np.roll(a, rng.integers(3, len(a) - 3), 0) * z).sum(1)) >= f(real) for _ in range(2000)])
            print(f"{'/'.join(names):13s} {n:2d}m {'or cash' if cash else '       '} {st(x['2008-06':'2014'])} | {st(x['2015':])} | p {p:.2f}")
print('hold SPY      same spans  ', st(M.SPY['2008-06':'2014']), '|', st(M.SPY['2015':])); print('hold VEU      same spans  ', st(M.VEU['2008-06':'2014']), '|', st(M.VEU['2015':]))

print('\n=== 8. does China\'s trend time VEU or SPY? next-month return when SSE is above / below its 10-month average')
up = (Mo.SSE > Mo.SSE.rolling(10).mean()).where(Mo.SSE.rolling(10).mean().notna())
for k in ('SPY', 'VEU', 'EEM'):
    y = M[k].shift(-1)
    for a, b in (('2007-04', '2014'), ('2015', None)): u, d = y[a:b][up[a:b] == 1].dropna(), y[a:b][up[a:b] == 0].dropna(); print(k, a, f'above {u.mean() * 100:+.2f}% (n{len(u)}) below {d.mean() * 100:+.2f}% (n{len(d)}) t {(u.mean() - d.mean()) / (u.var() / len(u) + d.var() / len(d)) ** .5:+.1f}')
own = (Mo > Mo.rolling(10).mean())
print('\nVEU / SPY ratio: next 12m VEU minus SPY after trailing 5y VEU lag; latest', f"5y SPY {(Mo.SPY.iloc[-1] / Mo.SPY.iloc[-61] - 1) * 100:.0f}% VEU {(Mo.VEU.iloc[-1] / Mo.VEU.iloc[-61] - 1) * 100:.0f}%", '| 12m', {k: round((Mo[k].iloc[-1] / Mo[k].iloc[-13] - 1) * 100, 1) for k in ('SPY', 'VEU', 'ASHR', 'FXI', 'MCHI')}, 'as of', Mo.index[-1].date())

print('\n=== 9. China windows in VEU, SPY (L-3 -> F+4 Lunar New Year; first 5 Shanghai sessions of November), 2008+')
S = D['SSE']; T = S.index; gap = pd.Series(T, T).diff().dt.days.shift(-1); L = np.where((gap >= 6) & T.month.isin([1, 2]))[0]
me = pd.Series(np.arange(len(T)), T).groupby(T.to_period('M')).last(); O = [i for p_, i in me.items() if p_.month == 10]
for lab, I, a in (('Lunar New Year', L, -3), ('early November', O, 0)):
    for k in ('VEU', 'SPY', 'EMXC'):
        x = D[k]; at = lambda d: x.index.searchsorted(d, side='right') - 1; y = pd.Series({T[i + 1].year: x.iloc[at(T[i + 5])] / x.iloc[at(T[i + a])] - 1 for i in I if T[i + a] > x.index[0] and i + 5 < len(T)})
        for h, z in (('to 2014', y[y.index < 2015]), ('2015+', y[y.index >= 2015])):
            if len(z) > 3: print(f'{lab} {k} {h}: {z.mean() * 100:+.2f}% up {(z > 0).sum()}/{len(z)}', end='  ')
    print()
