"""Best QQQ wheel rules on RKLB (from its 2021-08 listing): DD reference SPY / QQQ, calls 0.20 / 0.50, puts 0.20, plus never-call."""
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'RKLB')), '2021-09-01')
x, b = bt.t['RKLB'].ind, bt.t['RKLB'].bars
base = (x.adj < ind.ema(x.adj, 50)) & (x.adj < b.adj_open)
sq = ind.independent(x.adj, bt.t['QQQ'].ind.adj.reindex(x.index), bt.cfg.stock).isortino
S = {'ref SPY': base & (x.isortino < 0), 'ref QQQ': base & (sq < 0), 'never call': pd.Series(False, x.index)}
res = {}
for k, c in S.items():
    for pd_, cd in ((0.20, 0.50), (0.20, 0.20), (0.25, 0.20)):
        e, log = wheel(bt, 'RKLB', c, True, pd_, dte=7, exp_same=True, cd=cd)
        s = stats(e)
        res[f'{k} put {pd_} call {cd}'] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100, e.iloc[-1] / 1e6, sum(l[1] == 'assigned' for l in log))
bh = x.adj.reindex(bt.sessions).dropna(); s = stats(bh)
res['RKLB buy-hold'] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100, bh.iloc[-1] / bh.iloc[0], 0)
q = bt.t['QQQ'].ind
eq, _ = wheel(bt, 'QQQ', (q.adj < ind.ema(q.adj, 50)) & (q.isortino < 0) & (q.adj < bt.t['QQQ'].bars.adj_open), True, 0.20, dte=7, exp_same=True, cd=0.5)
s = stats(eq); res['QQQ wheel same period'] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100, eq.iloc[-1] / 1e6, 0)
for y in range(2021, 2027):
    a = bh[:str(y)].iloc[-len(bh[str(y)]) - 1:]; print('year', y, 'RKLB %+.0f%%' % ((a.iloc[-1] / a.iloc[0] - 1) * 100), 'dd %.0f%%' % ((a / a.cummax() - 1).min() * 100))
print(pd.DataFrame(res, index=['cagr', 'sharpe', 'max_dd', 'x money', 'assigned']).T.round(2).to_string())
