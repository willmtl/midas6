"""Call signal DD-score leg with QQQ instead of SPY as the reference (and both < 0). Single names, QQQ best config, 0.20 calls."""
import os
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
T = ('SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
bt = Backtest(dataclasses.replace(Config(), universe=T), '2020-03-02')
q = bt.t['QQQ'].ind.adj
res = {}
for tk in T[2:]:
    x, b = bt.t[tk].ind, bt.t[tk].bars
    base = (x.adj < ind.ema(x.adj, 50)) & (x.adj < b.adj_open)
    sq = ind.independent(x.adj, q.reindex(x.index), bt.cfg.stock).isortino
    V = {'ref SPY': base & (x.isortino < 0), 'ref QQQ': base & (sq < 0), 'both < 0': base & (x.isortino < 0) & (sq < 0),
         'either < 0': base & ((x.isortino < 0) | (sq < 0))}
    for k, c in V.items():
        e, log = wheel(bt, tk, c, True, dte=7, exp_same=True)
        s = stats(e)
        res[(k, tk)] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100, s['cagr 2020-22'] * 100, s['cagr 2023+'] * 100, c.reindex(bt.sessions).fillna(False).mean() * 100)   # % of backtest sessions, not since 2019
    print(tk, 'done', flush=True)
df = pd.DataFrame(res, index=['cagr', 'sharpe', 'dd', '20-22', '23+', 'signal %days']).T
_tmp = str('engine/reports/dd_ref.csv') + ".tmp"
df.to_csv(_tmp)
os.replace(_tmp, 'engine/reports/dd_ref.csv')
for m in df:
    print(m, '\n', df[m].unstack().assign(avg=lambda d: d.mean(axis=1)).round(2).to_string(), flush=True)
