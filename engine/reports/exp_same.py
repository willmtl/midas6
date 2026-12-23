"""Option expiring in profit (OTM): sell the next one at that expiry close instead of the next session (exp_same);
other fills stay next session. Wheel down+intra +roll on QQQ + 8 ETFs, 30- and 7-day options -> wheel/exp_same.csv."""
import os
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
E = ("QQQ", "SPY", "IWM", "GLD", "XLE", "XLF", "XLI", "XLP", "XLV")
bt = Backtest(dataclasses.replace(Config(), universe=E), "2020-03-02")
res = {}
for tk in E:
    c = rules(bt, tk)["down+intra"]
    for dte in (30, 7):
        for nm, kw in {"current, next": dict(), "current, same": dict(same=True), "hold under cost, same": dict(same=True, hold_under=True),
                       "expiry resale same close": dict(exp_same=True), "expiry resale same close, hold under cost": dict(exp_same=True, hold_under=True), "hold under cost, next": dict(hold_under=True)}.items():
            e, log = wheel(bt, tk, c, True, dte=dte, **kw)
            res[f"{tk} {dte}d {nm}"] = stats(e) | {k: sum(l[1] == k for l in log) for k in ("assigned", "called away")} | \
                                     {"puts": sum(l[1] == "sold P" for l in log)}
            print(tk, dte, nm, {k: round(v, 3) for k, v in res[f"{tk} {dte}d {nm}"].items()}, flush=True)
_tmp = str("engine/reports/wheel/exp_same.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/wheel/exp_same.csv")
