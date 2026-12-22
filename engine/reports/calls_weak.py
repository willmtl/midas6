"""Call delta: 0.20 base, constant 0.40 / 0.50, or 0.50 only while 'weak' (each definition). QQQ best config otherwise."""
import os
import dataclasses, numpy as np, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
T = ('SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
bt = Backtest(dataclasses.replace(Config(), universe=T), '2020-03-02')
rate = pd.Series(bt.rate).shift(1)   # FRED DTB3 for day d is published after the close: use the prior value
res = {}
for tk in T[1:]:
    x = bt.t[tk].ind
    e50 = ind.ema(x.adj, 50)
    W = {'ema20': x.adj < ind.ema(x.adj, 20), 'ema100': x.adj < ind.ema(x.adj, 100), 'ema200': x.adj < ind.ema(x.adj, 200),
         'spy bear': bt.regime.reindex(x.index).isin(('bear', 'strong_bear')), 'dd>10%': x.adj < 0.9 * x.adj.rolling(252, 1).max(),
         'ema50 falling': e50 < e50.shift(10), 'rates rising': (rate - rate.shift(63) > 0.0025).reindex(x.index).ffill().fillna(False)}
    c = rules(bt, tk)['down+intra']
    run = lambda cd: stats(wheel(bt, tk, c, True, cd=cd, dte=7, exp_same=True)[0])
    out = {'0.20': run(0.20), '0.40': run(0.40), '0.50': run(0.50)}
    out |= {'.50 if ' + w: run(pd.Series(np.where(s.fillna(False).astype(bool), 0.50, 0.20), x.index)) for w, s in W.items()}
    for k, s in out.items():
        res[(k, tk)] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100, s['cagr 2020-22'] * 100, s['cagr 2023+'] * 100)
    print(tk, 'done', flush=True)
df = pd.DataFrame(res, index=['cagr', 'sharpe', 'dd', '20-22', '23+']).T
_tmp = str('engine/reports/calls_weak.csv') + ".tmp"
df.to_csv(_tmp)
os.replace(_tmp, 'engine/reports/calls_weak.csv')
for m in df:
    print(m, '\n', df[m].unstack().assign(avg=lambda d: d.mean(axis=1)).round(2).to_string(), flush=True)
