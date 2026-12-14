import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import book, MAG7, OTHERS
from engine.experiments.wheel import stats
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + MAG7 + OTHERS), "2020-03-02")
res = {}
for u, nm in (("Mag 7", MAG7), ("others", OTHERS), ("all 26", MAG7 + OTHERS)):
    for slots in ((1, 3, 5) if u == "Mag 7" else (1, 3, 5, 10)):
        for pdl, dte in ((0.25, 7), (0.40, "vol")):
            for same in (False, True):
                e, log, inv = book(bt, nm, slots, pdl, dte=dte, same=same)
                res[f"{u}: {slots} slots; put {pdl}d {dte}DTE; {'same close' if same else 'next'}"] = stats(e) | {k: sum(1 for l in log if l[2] == k) for k in ("assigned", "called away", "sold")} | dict(invested=inv)
df = pd.DataFrame(res).T; df.to_csv("engine/reports/mag7_rotation/book.csv"); print(df.round(3).to_string())
