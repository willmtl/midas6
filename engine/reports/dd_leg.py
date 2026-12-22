"""Call signal: swap the DD-score leg for a drawdown-from-high leg (or drop it). Below EMA50 and red day kept. QQQ best config."""
import os
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
T = ('SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
bt = Backtest(dataclasses.replace(Config(), universe=T), '2020-03-02')
res = {}
for tk in T[1:]:
    x, b = bt.t[tk].ind, bt.t[tk].bars
    base = (x.adj < ind.ema(x.adj, 50)) & (x.adj < b.adj_open)
    off = 1 - x.adj / x.adj.cummax()
    V = {'dd score<0 (base)': base & (x.isortino < 0), 'no 2nd leg': base}
    V |= {f'off high>{p}%': base & (off > p / 100) for p in (5, 10, 15, 20)}
    V |= {'dd<0 or off>10%': base & ((x.isortino < 0) | (off > .10))}
    for k, c in V.items():
        e, log = wheel(bt, tk, c, True, dte=7, exp_same=True)
        s = stats(e)
        res[(k, tk)] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100, (e['2026'].iloc[-1] / e['2026'].max() - 1) * 100)
    print(tk, 'done', flush=True)
df = pd.DataFrame(res, index=['cagr', 'sharpe', 'dd', '2026 off peak']).T
_tmp = str('engine/reports/dd_leg.csv') + ".tmp"
df.to_csv(_tmp)
os.replace(_tmp, 'engine/reports/dd_leg.csv')
for m in df:
    print(m, '\n', df[m].unstack().assign(avg=lambda d: d.mean(axis=1)).round(2).to_string(), flush=True)
