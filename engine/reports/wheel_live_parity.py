"""Live script vs backtest, offline: the live call signal (wheel_live.call_signal) and earnings check
(wheel_live.earnings_soon, EODHD calendar) against the backtest's down+intra and earnings_block on recent sessions,
plus what the live checks say for the next session."""
import dataclasses, datetime as dt, sys, types
import pandas as pd

sys.modules.setdefault("ib_async", types.SimpleNamespace(IB=0, LimitOrder=0, Option=0, Stock=0, util=0))   # not needed offline
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import rules, earnings_block
from engine.live.wheel_live import earnings_soon

N = 260
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)[-N:]
bk = pd.Series(earnings_block(bt.sessions), pd.DatetimeIndex(bt.sessions))[sess]
live = pd.Series([bool(earnings_soon(d.date())) for d in sess], sess)
bad = bk != live
print(f"earnings skip, last {N} sessions: backtest {bk.sum()}, live {live.sum()}, mismatches {bad.sum()}")
for d in sess[bad]:
    print(f"  {d.date()} backtest {bk[d]} live {live[d]}: {earnings_soon(d.date())}")
nxt = (sess[-1] + pd.offsets.BDay()).date()   # the session after the data end (was hard-coded 2026-12-15, stale)
print(f"{nxt}: live earnings skip {bool(earnings_soon(nxt))} {earnings_soon(nxt)}; "
      f"down+intra on {sess[-1].date()}: {bool(rules(bt, 'QQQ')['down+intra'].get(sess[-1], False))}")
