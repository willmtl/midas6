"""Live QQQ wheel + stop: assigned shares closing X% under the cost basis are sold (call bought back), then puts resume
after `wait` sessions (user: "take the loss at a certain threshold and start selling puts again"), 2026-12-19.
EOD mid, 422,594 USD. Report wheel_stop_grid.txt."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block, stats

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
CALLS = rules(bt, "QQQ")["down+intra"]
f = lambda e: "%.2f / %.2f / %.2f" % tuple(100 * v if i != 1 else v for i, v in enumerate(list(stats(e).values())[:3]))
rows = []
for st in [None] + [(x, w) for x in (0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15) for w in (0, 5, 10)]:
    run = lambda puts: wheel(bt, "QQQ", calls=CALLS, roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=puts, stop=st)
    eq, log = run(~earnings_block(bt.sessions))
    s = run(~earnings_block(bt.sessions) & (pd.DatetimeIndex(bt.sessions) >= '2026-10-06'))[0]
    s = s[s.index >= '2026-10-05']
    n = sum('stop' in str(r[1]) for r in log)
    rows.append(('live (no stop)' if st is None else f'{int(100 * st[0])}% under cost, wait {st[1]}', n, f(eq), f(eq[:'2023-12-31']),
                 f(eq['2024-01-01':]), "%+.2f" % (100 * (s.iloc[-1] / s.iloc[0] - 1))))
    print(rows[-1], flush=True)
txt = __doc__ + "\n\nCAGR / Sharpe / max DD (%); stops = stop sales 2020-26; last column: started flat on 2026-10-06 like live\n" + pd.DataFrame(
    rows, columns=['rule', 'stops', 'all', 'IS 2020-23', 'OOS 2024+', 'since 10-06 %']).to_string(index=False)
open('engine/reports/wheel_stop_grid.txt', 'w').write(txt + '\n'); print(txt)
