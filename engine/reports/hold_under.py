"""'Assigned -> hold, no calls under cost': wheel down+intra +roll on the 9 ETFs, next vs same fills."""
import os
import dataclasses, sys
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
res = {}
for tk in ("QQQ", "SPY", "IWM", "GLD", "XLE", "XLF", "XLI", "XLP", "XLV"):
    bt = Backtest(dataclasses.replace(Config(), universe=tuple(dict.fromkeys(("SPY", tk)))), "2020-03-02")
    calls = rules(bt, tk)["down+intra"]
    for hu in (False, True):
        for same in (False, True):
            e, log = wheel(bt, tk, calls, True, same=same, hold_under=hu)
            res[f"{tk} {'hold under cost' if hu else 'current'}; {'same' if same else 'next'}"] = stats(e) | {k: sum(1 for l in log if l[1] == k) for k in ("assigned", "called away", "sold C")}
    print(tk, flush=True)
_tmp = str("engine/reports/wheel/etf_hold_under.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/wheel/etf_hold_under.csv")
