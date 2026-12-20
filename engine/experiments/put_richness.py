"""When are index puts overpriced? 30-day implied vol (VIX for SPY, VXN for QQQ, both variance-swap rates) vs the
realized vol of the next 21 sessions, 2017-2026 (Polygon bars start 2016-12), by condition known at the close of the entry day.
Seller edge per day = (IV^2 - RV^2) / (2 IV), vol points (variance-swap P&L, vega-normalized); hit = IV > RV.
t uses n / 21 as the sample size (21-day windows overlap). Bar: |t| >= 3.4, same sign in 2017-21 and 2022-26, SPY and QQQ.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/put_richness.py"""
import numpy as np, pandas as pd
from engine import data, indicators as ind

rows = []
for tk, ivs in (('SPY', 'VIXCLS'), ('QQQ', 'VXNCLS')):
    S = data.bars(tk, '2016-12-01', '2026-12-18').adj_close
    r = np.log(S).diff()
    iv = data.fred(ivs).reindex(S.index, method='ffill')
    rv = r[::-1].rolling(21).std()[::-1].shift(-1) * 252 ** .5 * 100        # next 21 sessions
    rv_past = r.rolling(21).std() * 252 ** .5 * 100
    ts = (data.fred('VIXCLS') / data.fred('VXVCLS')).reindex(S.index, method='ffill')
    dd = (1 - S / S.rolling(252, min_periods=1).max()) * 100
    f = pd.DataFrame(dict(edge=(iv ** 2 - rv ** 2) / (2 * iv), hit=iv > rv, iv=iv, spread=iv - rv_past, ts=ts, dd=dd,
                          up=S > S.rolling(200).mean(), rsi=ind.rsi(S, 14), vix5=iv / iv.shift(5) - 1)).dropna(subset=['edge', 'iv'])
    C = {'IV level': pd.cut(f.iv, [0, 13, 16, 20, 25, 30, 40, 99]),
         'IV - past RV21': pd.cut(f.spread, [-99, -5, 0, 3, 6, 10, 99]),
         'VIX / VIX3M': pd.cut(f.ts, [0, .85, .95, 1.05, 9]),
         'drawdown %': pd.cut(f.dd, [-1, 3, 7, 15, 25, 100]),
         'SMA200': f.up.map({True: 'above', False: 'below'}),
         'RSI14': pd.cut(f.rsi, [0, 30, 40, 60, 70, 100]),
         'IV 5d change': pd.cut(f.vix5, [-9, -.2, -.05, .05, .2, 9])}
    for c, b in C.items():
        for k, g in f.groupby(b, observed=True):
            n = len(g) / 21
            h = [g.edge[g.index < '2022'].mean(), g.edge[g.index >= '2022'].mean()]
            rows.append(dict(cond=c, bucket=str(k), tk=tk, days=len(g), edge=g.edge.mean(), t=g.edge.mean() / g.edge.std() * n ** .5,
                             hit=g.hit.mean() * 100, worst=g.edge.min(), h17_21=h[0], h22_26=h[1]))
o = pd.DataFrame(rows); o.round(3).to_csv('engine/reports/put_richness.csv', index=False)
w = o.pivot_table(index=['cond', 'bucket'], columns='tk', values=['days', 'edge', 't', 'hit', 'worst', 'h17_21', 'h22_26'], sort=False)
w.columns = [f'{a}_{b}' for a, b in w.columns]
pd.set_option('display.width', 250); print(w.round(1).to_string())
