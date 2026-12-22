"""Can the edge of a signal call (premium - intrinsic at expiry, % spot) be predicted at sale? Pooled over names, features known at the sale close."""
import dataclasses, numpy as np, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel
N = ('QQQ', 'QLD', 'TQQQ', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'RKLB')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY',) + N), '2021-09-01')
rows = []
for tk in N:
    t, x, b = bt.t[tk], bt.t[tk].ind, bt.t[tk].bars
    r = x.adj.pct_change(); rv = r.rolling(20).std() * 252 ** .5; e50 = ind.ema(x.adj, 50)
    sig = (x.adj < e50) & (x.isortino < 0) & (x.adj < b.adj_open)
    for l in wheel(bt, tk, sig, True, 0.20, dte=7, exp_same=True, cd=0.5)[1]:
        if l[1] != 'sold C' or pd.Timestamp(l[4]) > t.close.index[-1]: continue   # expiries past the data end: unsettled
        d, k, bid, ex = l[0], l[2], l[3], l[4]; S = t.close[d]; Sx = t.close[t.close.index[t.close.index <= ex][-1]]
        iv = (bid - max(S - k, 0)) / (0.4 * S * np.sqrt(max((ex - d).days, 1) / 365))   # shortcut: ATM approx of implied vol
        rows.append(dict(tk=tk, edge=(bid - max(Sx - k, 0)) / S * 100, iv_rv=iv / rv[d], prem=bid / S * 100, dd=x.isortino[d],
                         ema50=(x.adj[d] / e50[d] - 1) * 100, ret5=(x.adj[d] / x.adj.shift(5)[d] - 1) * 100,
                         off_high=(x.adj[d] / x.adj.rolling(252, 1).max()[d] - 1) * 100))
c = pd.DataFrame(rows); print('calls', len(c), 'mean edge %.2f' % c.edge.mean())
for f in ('iv_rv', 'prem', 'dd', 'ema50', 'ret5', 'off_high'):
    q = pd.qcut(c[f], 3, labels=['low', 'mid', 'high'])
    g = c.groupby(q, observed=True).edge.agg(['mean', 'count'])
    print(f'{f:9s} rank corr {c[f].rank().corr(c.edge.rank()):+.2f} | ' + ' | '.join(f'{i} {m:+.2f} (n{n})' for i, (m, n) in g.iterrows()))
