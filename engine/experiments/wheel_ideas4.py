"""Put entry by the shape of the signal day on the final wheel (QQQ, 7-day, 0.20-delta puts, 0.50-delta calls on
down+intra, +roll, exp_same, mega-cap earnings skip, tighter-spread ties, mid fills): a new put only on days that
pass the filter (it waits, flat, otherwise). Premium is richer after a down day; does waiting for one pay?

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_ideas4.py
"""
import dataclasses

import pandas as pd

from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    b = bt.t["QQQ"].bars; x = b.adj_close; r = x.pct_change(); r2 = ind.rsi(x, 2)
    runs = {"base": True, "red day (close < open)": b.adj_close < b.adj_open, "down close": r < 0,
            "not after a +1% day": r < 0.01, "not after a +1.5% day": r < 0.015, "RSI(2) < 50": r2 < 50,
            "RSI(2) < 70": r2 < 70, "close < 5-day mean": x < x.rolling(5).mean()}
    for name, f in runs.items():
        puts = ~blk & (f if isinstance(f, bool) else f.reindex(blk.index).fillna(False))
        e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=puts, fill=0.5)
        s = WH.stats(e)
        print(f"{name:24s} puts {sum(str(l[1]) == 'sold P' for l in log):4d}", " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()), flush=True)


if __name__ == "__main__":
    main()
