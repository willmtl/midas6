import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import book, MAG7, OTHERS
from engine.experiments.wheel import stats
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + MAG7 + OTHERS), "2020-03-02")
res = {"SPY buy-hold": stats(bt.t["SPY"].ind.adj.reindex(bt.sessions).dropna())}
adj = pd.DataFrame({k: bt.t[k].ind.adj for k in MAG7 + OTHERS}).reindex(bt.sessions)
res["all 26 equal weight"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
for slots in (5, 10):
    for pdl, dte in ((0.25, 7), (0.40, "vol")):
        for same in (False, True):
            e, log, inv = book(bt, MAG7 + OTHERS, slots, pdl, dte=dte, same=same, park=True)
            res[f"all 26: {slots} slots; put {pdl}d {dte}DTE; {'same close' if same else 'next'}; park SPY"] = stats(e) | dict(invested=inv)
df = pd.DataFrame(res).T; df.to_csv("engine/reports/mag7_rotation/book_park.csv"); print(df.round(3).to_string())
