"""Vol-rank triggers on the weekly wheel. rank = 20d realized vol's percentile within the name's past 252 sessions.
Base: down+intra calls, puts 0.25, hold under cost unless SPY bear, dte 7, exp_same, +roll."""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
T = ('SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
bt = Backtest(dataclasses.replace(Config(), universe=T), '2020-03-02')
hu = ~bt.regime.isin(('bear', 'strong_bear'))
res = {}
for tk in T[1:]:
    x, b = bt.t[tk].ind, bt.t[tk].bars
    rv = x.adj.pct_change().rolling(20).std()
    rk = rv.rolling(252, 60).rank(pct=True)
    hi, lo = rk > 0.7, rk < 0.3
    c = rules(bt, tk)['down+intra']
    dl = lambda h, m, l: pd.Series(np.where(hi, h, np.where(lo, l, m)), x.index)
    V = {'base': (c, 0.25, None),
         'calls hi vol': (c & (rk > 0.5), 0.25, None),
         'calls lo vol': (c & (rk <= 0.5), 0.25, None),
         'put .35 hi / .15 lo': (c, dl(0.35, 0.25, 0.15), None),
         'put .15 hi / .35 lo': (c, dl(0.15, 0.25, 0.35), None),
         'put .35 hi': (c, dl(0.35, 0.25, 0.25), None),
         'puts skip lo vol': (c, 0.25, ~lo),
         'puts only hi vol': (c, 0.25, rk > 0.5)}
    for k, (cc, p, pu) in V.items():
        s = stats(wheel(bt, tk, cc, True, p, dte=7, exp_same=True, hold_under=hu, puts=pu)[0])
        res[(k, tk)] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100)
    print(tk, 'done', flush=True)
df = pd.DataFrame(res, index=['cagr', 'sharpe', 'dd']).T
for m in ('cagr', 'sharpe', 'dd'):
    print(m, '\n', df[m].unstack().round(2 if m == 'sharpe' else 1).assign(avg=lambda d: d.mean(1)).round(2).to_string(), flush=True)
