"""Wheel 'down+intra +roll' (QQQ's best) and 'adaptive' on the ETFs with cached chains, next-session vs same-close fills."""
import os
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
res = {}
for tk in ("QQQ", "SPY", "IWM", "GLD", "XLE", "XLF", "XLI", "XLP", "XLV"):
    bt = Backtest(dataclasses.replace(Config(), universe=tuple(dict.fromkeys(("SPY", tk)))), "2020-03-02")
    res[f"{tk} buy-hold"] = stats(bt.t[tk].ind.adj.reindex(bt.sessions).dropna())
    R = rules(bt, tk)
    for name, roll in (("down+intra", True), ("adaptive", False)):
        calls, pd_ = R[name] if isinstance(R[name], tuple) else (R[name], 0.25)
        for same in (False, True):
            print(tk, name, same, flush=True)
            res[f"{tk} {name}{' +roll' if roll else ''}; {'same' if same else 'next'}"] = stats(wheel(bt, tk, calls, roll, pd_, same=same)[0])
_tmp = str("engine/reports/wheel/etf_same.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/wheel/etf_same.csv")
