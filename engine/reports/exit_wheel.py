"""Fixes for the 2026 drawdown on the weekly wheel (QQQ best config: down+intra calls, sells below cost, dte 7,
exp_same, +roll). weak = adj close < EMA50; bear = SPY regime bear/strong_bear."""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
T = ('SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
bt = Backtest(dataclasses.replace(Config(), universe=T), '2020-03-02')
res = {}
for tk in T[1:]:
    x = bt.t[tk].ind
    bear = bt.regime.reindex(x.index).isin(('bear', 'strong_bear'))
    weak = x.adj < x.ema50
    c = rules(bt, tk)['down+intra']
    V = {'base': {},
         'exit weak+bear': dict(exit=weak & bear),
         'exit weak+dd<0+bear': dict(exit=weak & (x.isortino < 0) & bear),
         'calls .35': dict(cd=0.35),
         'calls .50': dict(cd=0.50),
         'no roll when weak': dict(roll=~weak),
         'put .15 when weak': dict(pd_=pd.Series(np.where(weak, 0.15, 0.25), x.index)),
         'exit+calls.35+no roll': dict(exit=weak & bear, cd=0.35, roll=~weak),
         'same + no puts weak+bear': dict(exit=weak & bear, cd=0.35, roll=~weak, puts=~(weak & bear))}
    for k, kw in V.items():
        kw = dict(roll=True) | kw
        e, log = wheel(bt, tk, c, kw.pop('roll'), dte=7, exp_same=True, **kw)
        s = stats(e)
        res[(k, tk)] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100, s['cagr 2020-22'] * 100, s['cagr 2023+'] * 100,
                        (e.iloc[-1] / e['2026-09':].max() - 1) * 100)
    print(tk, 'done', flush=True)
df = pd.DataFrame(res, index=['cagr', 'sharpe', 'dd', '20-22', '23+', 'from 2026-09+ peak']).T
for m in df:
    print(m, '\n', df[m].unstack().assign(avg=lambda d: d.mean(1)).round(2).to_string(), flush=True)
