"""Per name: premium of the signal calls (0.50 delta, 7 days) vs what they paid out at expiry. Does more vol mean more edge?"""
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel
N = ('QQQ', 'QLD', 'TQQQ', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'RKLB')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY',) + N), '2021-09-01')
res = {}
for tk in N:
    t, x, b = bt.t[tk], bt.t[tk].ind, bt.t[tk].bars
    sig = (x.adj < ind.ema(x.adj, 50)) & (x.isortino < 0) & (x.adj < b.adj_open)
    _, log = wheel(bt, tk, sig, True, 0.20, dte=7, exp_same=True, cd=0.5)
    c = pd.DataFrame([(t.close[l[0]], l[2], l[3], t.close[t.close.index[t.close.index <= l[4]][-1]]) for l in log if l[1] == 'sold C' and pd.Timestamp(l[4]) <= t.close.index[-1]],   # expiries past the data end: unsettled
                     columns=['S', 'k', 'bid', 'Sx'])   # shortcut: ignores a split inside a 7-day call (rare)
    pay = (c.Sx - c.k).clip(lower=0)
    res[tk] = dict(n=len(c), prem=(c.bid / c.S).mean() * 100, paid=(pay / c.S).mean() * 100, edge=((c.bid - pay) / c.S).mean() * 100,
                   itm=(pay > 0).mean() * 100, worst=((c.bid - pay) / c.S).min() * 100)
print(pd.DataFrame(res).T.round(2).sort_values('prem').to_string())
