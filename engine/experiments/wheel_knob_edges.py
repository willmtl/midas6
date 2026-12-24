"""Knife-edge check of the other live wheel knobs (call delta, fill, put DTE) one at a time around the live setting,
after the put delta 0.20 peak turned out to be roll-vs-assignment luck."""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.metrics import stats
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
live = dict(pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208623, puts=~blk, fill=0.5)
runs = [("live", {})] + [(f"cd {v}", {"cd": v}) for v in (0.40, 0.45, 0.55, 0.60)] + [(f"fill {v}", {"fill": v}) for v in (0.3, 0.4, 0.6)] + [(f"dte {v}", {"dte": v}) for v in (5, 6, 8, 9)]
for nm, kw in runs:
    we, _ = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, **{**live, **kw})
    we.index = pd.DatetimeIndex(we.index).tz_localize(None).normalize()
    r = we.pct_change().dropna()
    e = we / we.iloc[0]   # from the start value, so day one's return counts
    out = []
    for sl, se in ((slice(None), slice(None)), (slice(None, "2022-12-31"), slice(None, "2022-12-31")),
                   (slice("2023-01-01", None), slice("2022-12-30", None))):   # 2023+ equity from the 2022 year-end close
        st = stats(e[se])
        out.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(252):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:10s} {' | '.join(out)}", flush=True)
print("[2020-03+ | to 2022 | 2023+] cagr / daily sharpe / daily max dd")
