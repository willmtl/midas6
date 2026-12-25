"""World ex-US ex-Canada as EFA (MSCI EAFE: developed ex US & Canada) + EEM (emerging): how close to VEU, does dropping Canada
matter, and its relation with US and China. xCA = 70% EFA + 30% EEM, monthly rebalanced (fixed weight, an assumption).
  python -I engine/experiments/veu_ex_canada.py engine/.cache/sse"""
import json, sys
import numpy as np
import pandas as pd

P = sys.argv[1]


def yh(s):
    r = json.load(open(f'{P}/{s}.json'))['chart']['result'][0]
    ix = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).normalize()
    x = pd.Series(r['indicators']['adjclose'][0]['adjclose'], ix).dropna(); return x[~x.index.duplicated(keep='last')]


D = {k: yh(k) for k in ('SPY', 'VEU', 'EFA', 'EEM', 'EWC', 'FXI', 'MCHI', 'ASHR')}
W = pd.DataFrame({k: v.resample('W-FRI').last() for k, v in D.items()}).pct_change(fill_method=None).iloc[1:-1]
Mo = pd.DataFrame({k: v.resample('ME').last() for k, v in D.items()}).iloc[:-1]; M = Mo.pct_change(fill_method=None)
for R in (W, M): R['xCA'] = .7 * R.EFA + .3 * R.EEM
ER = [('2007-04', '2014'), ('2015', '2020'), ('2021', '2026')]


def st(x, k=12):
    x = x.dropna(); e = (1 + x).cumprod(); return f"{(e.iloc[-1] ** (k / len(x)) - 1) * 100:+5.1f}% Sh {x.mean() / x.std() * k ** .5:5.2f} DD {(e / e.cummax().clip(lower=1) - 1).min() * 100:4.0f}%"


print('=== what VEU is made of (weekly fit)')
for a, b in ER:
    q = W[['VEU', 'EFA', 'EEM', 'EWC']][a:b].dropna(); B = q[['EFA', 'EEM', 'EWC']].values; w = np.linalg.lstsq(B, q.VEU, rcond=None)[0]
    print(f'{a}-{b}: EFA {w[0]:.2f} EEM {w[1]:.2f} Canada {w[2]:.2f} | R2 {1 - ((q.VEU - B @ w) ** 2).sum() / ((q.VEU - q.VEU.mean()) ** 2).sum():.3f} | corr VEU with xCA {W.VEU[a:b].corr(W.xCA[a:b]):.3f}')
print('\n=== returns'); [print(f'{k:5s}', ' | '.join(st(M[k][a:b]) for a, b in ER), '| all', st(M[k]['2007-04':])) for k in ('SPY', 'VEU', 'xCA', 'EFA', 'EEM', 'EWC')]
print('\nyears 2015+ %'); print((((1 + M[['SPY', 'VEU', 'xCA', 'EWC']]).resample('YE').prod() - 1) * 100)['2015':].round(0).astype(int).set_axis(range(2015, 2027)).T.to_string())
print('\n=== weekly correlation'); print(pd.DataFrame({f'{a}-{b}': {f'{p}/{q}': W[p][a:b].corr(W[q][a:b]) if W[[p, q]][a:b].dropna().shape[0] > 80 else np.nan for p, q in (('SPY', 'VEU'), ('SPY', 'xCA'), ('SPY', 'EWC'), ('FXI', 'VEU'), ('FXI', 'xCA'), ('ASHR', 'xCA'), ('SPY', 'FXI'))} for a, b in ER}).round(2).to_string())
print('\n=== SPY mixes'); [print(f'{lab:22s}', ' | '.join(st(x[a:b]) for a, b in ER)) for lab, x in (('100 SPY', M.SPY), ('80 SPY 20 VEU', .8 * M.SPY + .2 * M.VEU), ('80 SPY 20 xCA', .8 * M.SPY + .2 * M.xCA), ('75 SPY 20 xCA 5 FXI', .75 * M.SPY + .2 * M.xCA + .05 * M.FXI), ('60 SPY 40 xCA', .6 * M.SPY + .4 * M.xCA))]
print('\n=== hold the stronger of SPY and xCA by past return, monthly, 5 bp a side')
lv = pd.DataFrame({'SPY': (1 + M.SPY.fillna(0)).cumprod(), 'xCA': (1 + M.xCA.fillna(0)).cumprod()})['2003-05':]
for n in (1, 3, 6, 12):
    b = (lv.pct_change(n).dropna().idxmax(axis=1) == 'xCA').astype(float).shift(1).dropna(); x = b * M.xCA + (1 - b) * M.SPY - b.diff().abs() * 1e-3; print(f'{n:2d}m', ' | '.join(st(x[a:c]) for a, c in ER), f'| in xCA {b["2015":].mean() * 100:.0f}% 2015+; now', 'xCA' if lv.xCA.iloc[-1] / lv.xCA.iloc[-1 - n] > lv.SPY.iloc[-1] / lv.SPY.iloc[-1 - n] else 'SPY')
