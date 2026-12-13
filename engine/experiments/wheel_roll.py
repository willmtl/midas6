"""+roll expiry on the final wheel (QQQ, 0.20-delta 7-day puts, 0.50 calls, down+intra, earnings skip), $208,623: the
+roll buy-back normally resells a fresh ~7-day put; here it resells in the closed put's own expiration when that put had
lo..hi calendar days left (`roll_exp`), else the usual 7-day put.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_roll.py"""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})
V = {'final wheel (roll out to 7 days)': None, 'same expiry always': (0, 99), 'same expiry if >= 3 days left': (3, 99),
     'same expiry if >= 5 days left': (5, 99), 'same expiry if <= 2 days left': (0, 2), 'same expiry if <= 4 days left': (0, 4)}
res = {}
for k, r in V.items():
    e, log = W(roll_exp=r); s = stats(e)
    res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100,
                  rolls=sum(x[1] == 'rolled' for x in log), assigned=sum(x[1] == 'assigned' for x in log))
print(pd.DataFrame(res).T.round(2).to_string())
