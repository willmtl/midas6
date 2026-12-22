"""Best QQQ wheel (put 0.20, call 0.50, 7 days) with call rolls: buy the call back early, new call only on the call signal."""
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
x = bt.t['QQQ'].ind; sig = rules(bt, 'QQQ')['down+intra']
res = {}
V = [('hold to expiry (best)', None, None)] + [(f'{n} -> {to[0]:.2f}d {to[1]}d', cr, to) for n, cr in [('itm', 'itm'), ('up', 'up'), ('>EMA50', x.adj > ind.ema(x.adj, 50))]
                                                 for to in [(0.50, 14), (0.50, 30), (0.30, 7), (0.30, 14), (0.30, 30), (0.20, 30)]]
for name, cr, to in V:
    e, log = wheel(bt, 'QQQ', sig, True, 0.20, dte=7, exp_same=True, cd=0.5, croll=cr, croll_to=to)
    s = stats(e); h = len(e) // 2
    res[name] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, h1=stats(e.iloc[:h])['cagr'] * 100,
                     h2=stats(e.iloc[h - 1:])['cagr'] * 100, rolled=sum(l[1] == 'rolled C' for l in log), called=sum(l[1] == 'called away' for l in log),
                     calls=sum(l[1] == 'sold C' for l in log))
print(pd.DataFrame(res).T.round(2).to_string())
