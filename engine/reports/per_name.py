import os
import dataclasses, sys
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import rotate
from engine.experiments.wheel import stats
names = [n for n in open("engine/reports/wheel/names.txt").read().split() if n not in ("SNDK", "SPY", "QQQ")]
bt = Backtest(dataclasses.replace(Config(), universe=tuple(dict.fromkeys(["SPY", "QQQ"] + names))), "2020-03-02")
res = {}
for tk in names + ["SPY", "QQQ"]:
    res[(tk, "buy-hold")] = stats(bt.t[tk].ind.adj.reindex(bt.sessions).dropna())
    for pdl, dte in ((0.25, 7), (0.40, "vol")):
        e, log, inv = rotate(bt, pdl, dte=dte, resell=True, names=(tk,))
        res[(tk, f"{pdl}d {dte}")] = stats(e) | dict(trades=sum(1 for l in log if l[2] != "assigned"), invested=inv)
_tmp = str("engine/reports/mag7_rotation/per_name.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/per_name.csv")
