import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import book, MAG7, OTHERS
from engine.experiments.wheel import stats
NEW = tuple(open("engine/reports/top50_new.txt").read().split())
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + MAG7 + OTHERS + NEW), "2020-03-02")
res = {}
for u, nm in (("new 23", NEW), ("top 49", MAG7 + OTHERS + NEW)):
    adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm}).reindex(bt.sessions)
    res[f"{u} equal weight"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
    for slots in (3, 5):
        for pdl, dte in ((0.25, 7), (0.40, "vol")):
            for same in (False, True):
                e, log, inv = book(bt, nm, slots, pdl, dte=dte, same=same)
                res[f"{u}: {slots} slots; put {pdl}d {dte}DTE; {'same close' if same else 'next'}"] = stats(e) | {k: sum(1 for l in log if l[2] == k) for k in ("assigned", "sold")} | dict(invested=inv)
df = pd.DataFrame(res).T; df.to_csv("engine/reports/mag7_rotation/book50_3slot.csv"); print(df.round(3).to_string())
