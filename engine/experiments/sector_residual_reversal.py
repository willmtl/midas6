"""Sector residual reversal, standalone: each day regress the 9 original SPDR sectors on SPY (60d beta), sum the
residual over L days, z-score it by 60d residual vol. Buy the N most negative (oversold vs market), equal weight,
either long-only or beta-hedged with SPY. Signal at d's close, traded at d+1's close, 5 bp per side on turnover.
Also the mirror (buy most positive = residual momentum). Polygon daily starts 2016-12 (signals from 2017-03), IS < 2021-07 / OOS after.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/sector_residual_reversal.py"""
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return

ETFS = ('XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLU', 'XLB')
px = pd.DataFrame({k: data.bars(k, start='1999-01-01').adj_close for k in ETFS + ('SPY',)}).dropna()
r = pd.DataFrame({k: total_return(k, "1999-01-01")[0] for k in px}).reindex(px.index).pct_change().fillna(0)   # with dividends (adj_close is split-only)
m = r.SPY
beta = pd.DataFrame({k: r[k].rolling(60).cov(m) / m.rolling(60).var() for k in ETFS})
res = pd.DataFrame({k: r[k] - beta[k] * m for k in ETFS})
vol = res.rolling(60).std()

def stats(x):
    x = x.dropna(); x = x[x.index >= '2000-01-01']
    s = lambda y: (y.mean() / y.std() * 252 ** .5) if y.std() > 0 else 0
    eq = (1 + x).cumprod()
    return dict(cagr=(eq.iloc[-1] ** (252 / len(x)) - 1) * 100, sharpe=s(x), max_dd=(eq / eq.cummax().clip(lower=1) - 1).min() * 100,
                sh_is=s(x[x.index < '2021-07-01']), sh_oos=s(x[x.index >= '2021-07-01']))

out = {}
for L in (1, 5, 20):
    z = res.rolling(L).sum() / (vol * L ** .5)
    for n in (1, 3):
        for side, asc in (('reversal', True), ('momentum', False)):
            rk = z.rank(axis=1, ascending=asc)
            w = (rk <= n).astype(float).div(n).where(z.notna().all(axis=1), 0, axis=0)
            if L > 1:   # rebalance every L days to keep turnover sane
                w = w.where(pd.Series(range(len(w)), w.index) % L == 0).ffill().fillna(0)
            w = w.shift(2)   # signal at d's close, traded at d+1's close, earns from d+2
            cost = w.diff().abs().sum(axis=1) * 5e-4
            lo = (w * r[list(ETFS)]).sum(axis=1) - cost
            hb = (w * beta.shift(2)).sum(axis=1)   # SPY hedge for portfolio beta
            hedged = lo - hb * m - hb.diff().abs() * 5e-4
            out[f'{side} L{L} top{n} long'] = stats(lo)
            out[f'{side} L{L} top{n} hedged'] = stats(hedged)
print(px.index[0].date())
out['SPY buy-hold'] = stats(m)
out['equal-weight sectors'] = stats(r[list(ETFS)].mean(axis=1))
print(pd.DataFrame(out).T.round(2).to_string())
