"""Losing-put exit with a cooldown on the final wheel: buy the short put back at the next session's ask once QQQ closes
below its strike and the put's close ask reaches `mult` x the premium; with the cooldown no new put is sold until the old
expiry session, without it the put is replaced as usual (isolates the exit from the replacement). Also each variant at
the leverage matching the final wheel's max drawdown (1.0..2.0 grid), IS <= 2023, OOS 2024+."""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
run = lambda L=1.0, ps=None: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5,
                                   cap=208_627, puts=~pd.Series(earnings_block(bt.sessions), sess), lev=L, pstop=ps)
row = lambda e, log: stats(e) | {"IS": stats(e[:'2023-12-31'])["cagr"], "OOS": stats(e['2024-01-01':])["cagr"],
                                 "IS shp": stats(e[:'2023-12-31'])["sharpe"], "OOS shp": stats(e['2024-01-01':])["sharpe"],
                                 "stops": sum(l[1] == "stopped P" for l in log), "assigned": sum(l[1] == "assigned" for l in log)}
base = run()
res, grid = {"final wheel": row(*base)}, np.arange(1.0, 2.01, 0.1)
for m in (1.5, 2.0, 3.0):
    for w in (True, False):
        k = f"{m}x {'cooldown' if w else 'replace'}"
        r = res[k] = row(*run(ps=(m, w)))
        if r["max_dd"] > res["final wheel"]["max_dd"]:      # shallower DD: lever up to the wheel's DD
            dd = [(L, row(*run(L, (m, w)))) for L in grid]
            L, rl = max((x for x in dd if x[1]["max_dd"] >= res["final wheel"]["max_dd"]), key=lambda x: x[0])
            res[f"{k} @{L:.1f}x"] = rl
print(pd.DataFrame(res).T.round(3).to_string())
