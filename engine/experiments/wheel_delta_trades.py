"""Trade logs of the 0.19 / 0.20 / 0.21 put-delta wheels around the months that decide their gap (2022-01, 2022-04, 2022-11, 2026-04/05):
is there a shared cause (VIX level, round-number strike) or just a different assignment state?"""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
win = [("2021-12-20", "2022-02-05"), ("2022-03-25", "2022-05-05"), ("2022-10-20", "2022-12-05"), ("2026-03-20", "2026-06-05")]
for pdl in (0.19, 0.20, 0.21):
    _, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=pdl, dte=7, exp_same=True, cd=0.5, cap=208623, puts=~blk, fill=0.5)
    for a, b in win:
        ev = [x for x in log if a <= str(pd.Timestamp(x[0]).date()) <= b and not str(x[1]).startswith("sold P")]
        print(f"delta {pdl} {a}..{b}: " + "; ".join(f"{pd.Timestamp(x[0]).date()} {x[1]}" + (f" {x[2]:g}" if len(x) > 2 else "") for x in ev), flush=True)
    puts = [x for x in log if str(x[1]) == "sold P" and "2026-03-20" <= str(pd.Timestamp(x[0]).date()) <= "2026-04-15"]
    print(f"delta {pdl} 2026 puts: " + "; ".join(f"{pd.Timestamp(x[0]).date()} K{x[2]:g}" for x in puts), flush=True)
