"""Pre-market gap roll: on a session whose open gaps at least g below the prior close (optionally also below the put's
sale spot), buy the short put back at the open and sell the next put on that close (as after an expiry in profit).
No intraday option quotes: the open price is Black-Scholes at the open spot with the higher of the contract's IV at the
prior and at this close, and twice the prior close's spread (pre-market is thin); fill 0.5 = mid, 0 = that ask.
Baseline = the final wheel with the live tighter-spread tie rule.

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/live/gapdown.py
"""
import dataclasses
import inspect

import pandas as pd

from engine import vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

GAP_CODE = '''
        if GAP and short and short["right"] == "P" and i and short["day"] < d < short["exp_s"] and d not in t.splits and O[d] < S[sess[i - 1]] * (1 - GAP[0]) and (not GAP[1] or O[d] < short["spot"]):
            q0, q1 = quote(t, bt, sess[i - 1], short), quote(t, bt, d, short)
            if q0 is not None and q1 is not None:
                mid = vol.bs_price(O[d], short["strike"], q1["T"] + 6.5 / 24 / 365.25, max(q0.iv, q1.iv) * IVM, "P", bt.rate[d])
                cash -= (mid + (1 - 2 * GAP[2]) * (q0.ask - q0.bid)) * 100 * short["n"]; short = None; xp = True; log.append((d, "gap"))
'''
ANCHOR = '        if long and d >= long["exp_s"]:'
src = inspect.getsource(WH.wheel)
assert src.count(ANCHOR) == 1
IVM = 1.0  # IV multiplier at the open (sensitivity)
exec(src.replace(ANCHOR, GAP_CODE.strip("\n") + "\n" + ANCHOR), WH.__dict__)   # wheel() with the gap branch, file untouched


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.IVM, WH.vol, WH.O = 1.0, vol, bt.t["QQQ"].bars["open"]
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    for gap in [None] + [(g, below, f) for g in (0.005, 0.01, 0.015, 0.02, 0.03) for below in (False, True) for f in (0.5, 0.0)]:
        WH.GAP = gap
        e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
        s = WH.stats(e)
        print(gap, f"gaps {sum(x[1] == 'gap' for x in log)} rolls {sum(x[1] == 'rolled' for x in log)}",
              " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()), flush=True)


if __name__ == "__main__":
    main()
