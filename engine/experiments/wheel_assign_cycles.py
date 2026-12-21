"""Live QQQ wheel: each assignment cycle (assigned -> called away), P&L per share vs basis (put strike - put premium),
shares only and with call premiums. User: "how many time do we have assignment but close it in losses", 2026-12-20. Mid, 422,594 USD."""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
eq, log = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~earnings_block(bt.sessions))
rows, put, cyc = [], None, None
for r in log:
    if r[1] == "sold P": put = r
    elif r[1] == "assigned": cyc = dict(start=r[0], basis=put[2] - put[3], calls=0.0, n=0)
    elif r[1] == "sold C" and cyc: cyc.update(calls=cyc["calls"] + r[3], n=cyc["n"] + 1, k=r[2])
    elif r[1] == "called away" and cyc:
        rows.append(dict(start=cyc["start"], end=r[0], days=(r[0] - cyc["start"]).days, basis=cyc["basis"], out=cyc["k"], calls=cyc["n"],
                         shares=cyc["k"] - cyc["basis"], total=cyc["k"] - cyc["basis"] + cyc["calls"])); cyc = None
T = pd.DataFrame(rows)
T["year"] = pd.DatetimeIndex(T.start).year
s = lambda x: pd.Series({"cycles": len(x), "share loss": (x.shares < 0).sum(), "loss incl calls": (x.total < 0).sum(),
                         "avg total $/sh": x.total.mean(), "worst $/sh": x.total.min(), "avg days": x.days.mean()})
txt = (__doc__ + "\n\n" + pd.concat([T.groupby("year").apply(s), s(T).to_frame("all").T]).round(2).to_string()
       + "\n\nLosing cycles (incl calls)\n" + T[T.total < 0].round(2).to_string(index=False) + f"\n\nOpen at end: {cyc}")
open("engine/reports/wheel_assign_cycles.txt", "w").write(txt + "\n"); print(txt)
