"""Which definition of 'weak' works best for the wheel fixes? Each definition drives: exit (sell shares when weak),
no roll when weak, and the combination (exit + calls 0.35 + no roll when weak). Base: QQQ best config."""
import os
import dataclasses, pandas as pd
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
    W = {'ema20': x.adj < ind.ema(x.adj, 20), 'ema50': x.adj < e50, 'ema100': x.adj < ind.ema(x.adj, 100),
         'ema200': x.adj < ind.ema(x.adj, 200), 'spy bear': bt.regime.reindex(x.index).isin(('bear', 'strong_bear')),
         'dd>10%': x.adj < 0.9 * x.adj.rolling(252, 1).max(), 'ema50 falling': e50 < e50.shift(10),
         'rates rising': (rate - rate.shift(63) > 0.0025).reindex(x.index).ffill().fillna(False)}
    c = rules(bt, tk)['down+intra']
    run = lambda **kw: stats(wheel(bt, tk, c, kw.pop('roll', True), dte=7, exp_same=True, **kw)[0])
    out = {('base', '-'): run()}
    for w, s in W.items():
        s = s.fillna(False).astype(bool)
        out |= {(w, 'exit'): run(exit=s), (w, 'no roll'): run(roll=~s), (w, 'combo'): run(exit=s, cd=0.35, roll=~s)}
    for k, s in out.items():
        res[k + (tk,)] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100, s['cagr 2020-22'] * 100, s['cagr 2023+'] * 100)
    print(tk, 'done', flush=True)
df = pd.DataFrame(res, index=['cagr', 'sharpe', 'dd', '20-22', '23+']).T
_tmp = str('engine/reports/weak_defs.csv') + ".tmp"
df.to_csv(_tmp)
os.replace(_tmp, 'engine/reports/weak_defs.csv')
for m in df:
    print(m, '\n', df[m].unstack().assign(avg=lambda d: d.mean(1)).round(2).to_string(), flush=True)
