"""Live QQQ wheel: skip below-cost calls (or sell 0.20-delta calls) only when a fast drop / oversold signal says a V-rebound is
likely (user: "any way to detect those?" after calls below cost were called away on rebounds), 2026-12-20. Mid fills, 422,594 USD.
Report wheel_rebound_calls.txt."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block, stats

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
C, CALLS = bt.t['QQQ'].close, rules(bt, "QQQ")["down+intra"]
d = C.diff(); RSI = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())
DT = {'RSI(14) < 30': RSI < 30, 'RSI(14) < 35': RSI < 35, 'QQQ -7% in 10d': C < 0.93 * C.rolling(10).max(),
      'QQQ -10% in 20d': C < 0.90 * C.rolling(20).max(), 'QQQ >5% under SMA20': C < 0.95 * C.rolling(20).mean(),
      '10d realized vol > 30%': C.pct_change().rolling(10).std() * 252 ** 0.5 > 0.30}
V = {'live (0.50 calls below cost ok)': {}, 'never below cost': dict(hold_under=True),
     **{f'no call below cost if {k}': dict(hold_under=g) for k, g in DT.items()},
     **{f'call delta 0.20 if {k}': dict(cd=g.map({True: 0.20, False: 0.5})) for k, g in DT.items()}}
f = lambda e: "%.2f / %.2f / %.2f" % tuple(100 * v if i != 1 else v for i, v in enumerate(list(stats(e).values())[:3]))
rows = []
for k, kw in V.items():
    run = lambda puts: wheel(bt, "QQQ", **{'calls': CALLS, 'roll': True, 'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5,
                                           'cap': 422_594, 'puts': puts, **kw})[0]
    eq, s = run(~earnings_block(bt.sessions)), run(~earnings_block(bt.sessions) & (pd.DatetimeIndex(bt.sessions) >= '2026-10-06'))
    s = s[s.index >= '2026-10-05']
    rows.append((k, f(eq), f(eq[:'2023-12-31']), f(eq['2023-12-29':]), "%+.2f" % (100 * (s.iloc[-1] / s.iloc[0] - 1))))
    print(rows[-1], flush=True)
txt = __doc__ + "\n\nCAGR / Sharpe / max DD (%); last column: started flat on 2026-10-06 like live\n" + pd.DataFrame(
    rows, columns=['rule', 'all', 'IS 2020-23', 'OOS 2024+', 'since 10-06 %']).to_string(index=False)
open('engine/reports/wheel_rebound_calls.txt', 'w').write(txt + '\n'); print(txt)
