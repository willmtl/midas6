"""Margin on the final wheel (QQQ, 7-day, 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap
earnings skip, tighter-spread ties, mid fills): puts sized on lev x equity cash; negative cash pays the T-bill rate +
borrow. No margin calls modelled; check the worst day's margin use separately. $208,623 start (the live account).

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_lev.py
"""
import dataclasses

import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    for borrow in (0.01, 0.015):
        for lev in (1.0, 1.1, 1.2, 1.25, 1.3, 1.4, 1.5):
            e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208623, puts=~blk, fill=0.5, lev=lev, borrow=borrow)
            s = WH.stats(e); y = e.resample("YE").last().pct_change().fillna(e.resample("YE").last().iloc[0] / e.iloc[0] - 1)
            print(f"borrow +{borrow:.3f} lev {lev:.2f}", " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()),
                  "| years", " ".join(f"{v * 100:.0f}" for v in y), flush=True)


if __name__ == "__main__":
    main()
