"""Best QQQ wheel (put 0.20, call 0.50, 7 days) with take profit: buy back at the next session once the ask <= x% of the premium."""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sig = rules(bt, 'QQQ')['down+intra']
res = {}
for name, kw in [('no take (best)', {}), ('take 50% puts+calls', dict(take=0.5)), ('take 50% puts', dict(take=0.5, take_rights='P')),
                 ('take 50% calls', dict(take=0.5, take_rights='C')), ('take 25% puts+calls', dict(take=0.25)), ('take 75% puts+calls', dict(take=0.75)),
                 ('99% profit', dict(take=0.01)), ('95% profit', dict(take=0.05)), ('90% profit', dict(take=0.10)), ('90% profit puts', dict(take=0.10, take_rights='P'))]:
    e, log = wheel(bt, 'QQQ', sig, True, 0.20, dte=7, exp_same=True, cd=0.5, **kw)
    s = stats(e); h = len(e) // 2
    res[name] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, h1=stats(e.iloc[:h])['cagr'] * 100,
                     h2=stats(e.iloc[h - 1:])['cagr'] * 100, took=sum(l[1] == 'took' for l in log), sold=sum(l[1].startswith('sold') for l in log))
print(pd.DataFrame(res).T.round(2).to_string())
