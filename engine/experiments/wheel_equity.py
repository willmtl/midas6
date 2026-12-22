"""Daily equity of the final wheel (earnings skip, exp_same), $208,627 start -> engine/reports/wheel_final_equity.csv, for blending with the stock books."""
import os
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
          puts=~pd.Series(earnings_block(bt.sessions), sess))[0].reindex(sess).ffill().fillna(208_627)
_tmp = str("engine/reports/wheel_final_equity.csv") + ".tmp"
e.rename("wheel").to_csv(_tmp)
os.replace(_tmp, "engine/reports/wheel_final_equity.csv")
print(e.iloc[[0, -1]])
