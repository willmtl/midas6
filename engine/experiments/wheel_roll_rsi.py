"""Live QQQ wheel; turn the put roll off while QQQ RSI(14) < t (take assignment, hold shares into the rebound) instead of
rolling away the low. Assignment then comes from a rule, not path luck. Also: no roll at all. 2026-12-21."""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
DOC = __doc__
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
C = bt.t['QQQ'].close; d = C.diff()
RSI = (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())).reindex(bt.sessions)
def st(e):
    r = e.pct_change().dropna(); f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
out = [DOC, f"{'':36s} full 2020-03..        | IS 2020-23            | OOS 2024+          | assigned"]
for lbl, roll in [('live (roll always)', True), ('no roll', False)] + [(f'no roll while RSI < {t}', RSI >= t) for t in (30, 35, 40, 45)]:
    e, log = WH.wheel(bt, "QQQ", calls=WH.rules(bt, "QQQ")["down+intra"], roll=roll, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~WH.earnings_block(bt.sessions))
    out.append(f"{lbl:36s} {st(e)} | {sum(x[1] == 'assigned' for x in log)}")
print('\n'.join(out)); open('engine/reports/wheel_roll_rsi.txt', 'w').write('\n'.join(out) + '\n')
