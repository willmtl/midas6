"""Live QQQ wheel with alternative call / assigned-share rules, most gated on a downtrend (user: calls sold below cost
"probably need to be revised in a downtrend", "we need to test a bunch of alternatives"), 2026-12-19. EOD mid, 422,594 USD.
Earlier: hold_under always 22.97 / 1.15 / -33.71 vs live 31.31 / 1.83 / -9.56 (RESEARCH_LOG). Report wheel_downtrend_calls.txt."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block, stats

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
C, CALLS = bt.t['QQQ'].close, rules(bt, "QQQ")["down+intra"]
DT = {'QQQ < SMA50': C < C.rolling(50).mean(), 'QQQ < SMA200': C < C.rolling(200).mean(),
      'SMA20 < SMA50': C.rolling(20).mean() < C.rolling(50).mean(), '>10% under 52w high': C < 0.9 * C.rolling(252, min_periods=1).max()}
V = {'live (0.50 calls below cost ok)': {}, 'never below cost': dict(hold_under=True),
     **{f'no call below cost if {k}': dict(hold_under=g) for k, g in DT.items()},
     **{f'call delta {x} if {k}': dict(cd=g.map({True: x, False: 0.5})) for x in (0.20, 0.30) for k, g in DT.items()},
     **{f'call every day if {k}': dict(calls=CALLS.reindex(C.index, fill_value=False) | g) for k, g in DT.items()},
     **{f'calls {n}d': dict(cdte=n) for n in (14, 30)},
     **{f'stop shares {int(100 * f)}% under cost': dict(stop=(f, 5)) for f in (0.05, 0.10, 0.15)},
     **{f'sell shares on cross under {k}': dict(exit=g & ~g.shift(1, fill_value=False)) for k, g in DT.items()},
     'roll tested call up/out (0.30, 7d)': dict(croll="itm", croll_to=(0.30, 7)),
     'roll tested call up/out (0.30, 30d)': dict(croll="itm", croll_to=(0.30, 30)),
     'call take profit 80%': dict(take=0.2, take_rights="C")}
f = lambda e: "%.2f / %.2f / %.2f" % tuple(100 * v if i != 1 else v for i, v in enumerate(list(stats(e).values())[:3]))
rows = []
for k, kw in V.items():
    run = lambda puts: wheel(bt, "QQQ", **{'calls': CALLS, 'roll': True, 'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5,
                                           'cap': 422_594, 'puts': puts, **kw})[0]
    eq, s = run(~earnings_block(bt.sessions)), run(~earnings_block(bt.sessions) & (pd.DatetimeIndex(bt.sessions) >= '2026-10-06'))
    s = s[s.index >= '2026-10-05']
    rows.append((k, f(eq), f(eq[:'2023-12-31']), f(eq['2024-01-01':]), "%+.2f" % (100 * (s.iloc[-1] / s.iloc[0] - 1))))
    print(rows[-1], flush=True)
txt = __doc__ + "\n\nCAGR / Sharpe / max DD (%); last column: started flat on 2026-10-06 like live\n" + pd.DataFrame(
    rows, columns=['rule', 'all', 'IS 2020-23', 'OOS 2024+', 'since 10-06 %']).to_string(index=False)
open('engine/reports/wheel_downtrend_calls.txt', 'w').write(txt + '\n'); print(txt)
