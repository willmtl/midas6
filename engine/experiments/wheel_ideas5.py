"""Far out-of-the-money calls on assigned shares between call signals, on the final wheel (QQQ, 7-day, 0.20-delta puts,
0.50-delta calls on down+intra, +roll, exp_same, mega-cap earnings skip, tighter-spread ties, mid fills): on call-signal
days a 0.50-delta call as before; on the other days a call of delta x instead of holding the shares bare.

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_ideas5.py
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
    for x in (None, 0.05, 0.10, 0.15):
        calls, cd = (call, 0.5) if x is None else (pd.Series(True, call.index), pd.Series(0.5, call.index).where(call, x))
        e, log = WH.wheel(bt, "QQQ", calls, True, pd_=0.20, dte=7, exp_same=True, cd=cd, cap=1e6, puts=~blk, fill=0.5)
        s = WH.stats(e)
        print(f"off-signal call delta {x}", {k: sum(l[1] == k for l in log) for k in ("assigned", "called away")},
              " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()), flush=True)

if __name__ == "__main__":
    main()
