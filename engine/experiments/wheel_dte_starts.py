"""Path dependence of the put expiry: the wheel restarted from several start dates (flat, cash), put 5-9 DTE, calls 7.
Few assignments (about 15 in 6.8 years), so the start date and expiry decide which rallies are held in shares."""
import dataclasses, inspect
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

A = 'if sess_dte and right == "P" else dte, (dl'
SRC = inspect.getsource(WH.wheel); assert SRC.count(A) == 1
exec(SRC.replace(A, 'if sess_dte and right == "P" else (dte if right == "P" else 7), (dl'), WH.__dict__)   # put DTE only
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
print('CAGR % / max DD % to 2026-12, by start date', flush=True)
for start in ('2020-03-02', '2020-09-01', '2021-03-01', '2021-09-01', '2022-03-01', '2022-09-01', '2023-03-01', '2023-09-01', '2024-03-01', '2024-09-01'):
    bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), start)
    base = dict(calls=WH.rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, exp_same=True, cd=0.5, cap=208_623, puts=~WH.earnings_block(bt.sessions))
    q = bt.t['QQQ'].ind.adj.reindex(pd.DatetimeIndex(bt.sessions))
    out = []
    for n in (5, 6, 7, 8, 9):
        s = WH.stats(WH.wheel(bt, 'QQQ', **(base | dict(dte=n)))[0])
        out.append(f"{n}d {s['cagr'] * 100:5.1f}/{s['max_dd'] * 100:5.1f}")
    print(start, ' | '.join(out), f"| QQQ {((q.iloc[-1] / q.iloc[0]) ** (252 / (len(q) - 1)) - 1) * 100:5.1f}", flush=True)
