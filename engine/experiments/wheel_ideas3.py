"""Three more ideas on the final wheel (QQQ, 0.20-delta 7-day puts, 0.50 calls, down+intra, earnings skip), $208,623:
  retune  put delta / expiry / call delta again now that the skip removes the riskiest weeks
  spread  during the earnings window sell the put anyway, with a long put `frac` below it (wheel wing=)
  lev     puts sized on lev x cash (margin), which fills the 4th contract the 10.7% rounding gap leaves out
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_ideas3.py retune|spread|lev"""
import dataclasses, sys, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})[0]
V = {'final wheel': {}}
if sys.argv[1] == 'retune':
    V |= {f'put delta {p}': dict(pd_=p) for p in (0.15, 0.25, 0.30)} | {f'{n}-day options': dict(dte=n) for n in (5, 10, 14)} | {f'call delta {c}': dict(cd=c) for c in (0.3, 0.4, 0.6)}
elif sys.argv[1] == 'spread':
    V |= {f'put spread {f:.0%} wide in the window': dict(puts=None, wing=(f, blk)) for f in (0.03, 0.05, 0.10)}
else:
    V |= {f'lev {l}': dict(lev=l) for l in (1.1, 1.2, 1.3)}
res = {}
for k, kw in V.items():
    s = stats(W(**kw)); res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
print(pd.DataFrame(res).T.round(2).to_string())
