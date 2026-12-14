"""Does beta decide whether selling calls on the signal pays? Per name: beta / vol vs SPY, wheel with calls 0.50 vs never-call (2021-09 on)."""
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
N = ('QQQ', 'QLD', 'TQQQ', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'RKLB')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY',) + N), '2021-09-01')
rm = bt.t['SPY'].ind.adj.pct_change()
res = {}
for tk in N:
    x, b = bt.t[tk].ind, bt.t[tk].bars
    r = x.adj.pct_change().loc['2021-09-01':]; m = rm.reindex(r.index)
    sig = (x.adj < ind.ema(x.adj, 50)) & (x.isortino < 0) & (x.adj < b.adj_open)
    c = stats(wheel(bt, tk, sig, True, 0.20, dte=7, exp_same=True, cd=0.5)[0])
    n = stats(wheel(bt, tk, pd.Series(False, x.index), True, 0.20, dte=7, exp_same=True, cd=0.5)[0])
    res[tk] = dict(beta=r.cov(m) / m.var(), vol=r.std() * 252 ** .5 * 100, idio=(r - r.cov(m) / m.var() * m).std() * 252 ** .5 * 100,
                   calls=c['cagr'] * 100, calls_dd=c['max_dd'] * 100, never=n['cagr'] * 100, never_dd=n['max_dd'] * 100)
d = pd.DataFrame(res).T; d['gain'] = d.calls - d.never
print(d.round(2).sort_values('beta').to_string())
print('corr gain vs beta %.2f, vs vol %.2f, vs idio %.2f' % (d.gain.corr(d.beta), d.gain.corr(d.vol), d.gain.corr(d.idio)))
