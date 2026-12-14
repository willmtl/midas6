import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import rotate, MAG7, OTHERS
from engine.experiments.wheel import stats
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + MAG7 + OTHERS), "2020-03-02")
res = {}
for u, nm in (("Mag 7", MAG7), ("others", OTHERS)):
    for pdl, dte in ((0.25, 7), (0.40, "vol")):
        for same in (False, True):
            e, log, inv = rotate(bt, pdl, dte=dte, resell=True, names=nm, same=same)
            res[f"{u}: put {pdl}d {dte}DTE; resell; {'same close' if same else 'next session'}"] = stats(e) | {k: sum(1 for l in log if l[2] == k) for k in ("assigned", "called away", "sold")}
df = pd.DataFrame(res).T; df.to_csv("engine/reports/mag7_rotation/same_close.csv"); print(df.round(3).to_string())
