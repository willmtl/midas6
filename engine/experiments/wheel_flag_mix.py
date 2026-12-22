"""Final QQQ wheel monthly returns ($208,623 start, mid fills) to engine/live/state/wheel_monthly.csv, for the unleveraged
two-account mix with the stock-picking flagship (.data/studies/flagship_history.json monthly_net).

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_flag_mix.py
"""
import os
import dataclasses

import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
e, _ = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208623, puts=~blk, fill=0.5)
m = e.resample("ME").last()
_tmp = str("engine/live/state/wheel_monthly.csv") + ".tmp"
(m / m.shift(1, fill_value=208623) - 1).to_csv(   # month one from the starting capital, not dropped
_tmp)
os.replace(_tmp, "engine/live/state/wheel_monthly.csv")
print(WH.stats(e))
