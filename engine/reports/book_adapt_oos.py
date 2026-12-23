"""Regime and intraday volatility as inputs on the top-49 book (10 slots). adapt -> (put delta, put days, call RSI)."""
import os
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import book, MAG7, OTHERS
from engine.experiments.wheel import stats
NEW = tuple(open("engine/reports/top50_new.txt").read().split())
U = MAG7 + OTHERS + NEW
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + U), "2020-03-02")
bear = bt.regime.isin(("bear", "strong_bear"))
F = {}
for k in U:
    x, b = bt.t[k].ind, bt.t[k].bars
    rv = x.adj.pct_change().rolling(20).std()
    pk = (np.log(b.high / b.low) ** 2 / (4 * np.log(2))).rolling(20).mean() ** .5       # Parkinson intraday vol
    F[k] = pd.DataFrame(dict(hv=rv > rv.rolling(252).median(), hiv=pk > pk.rolling(252).median(),
                             whip=(pk / rv) > (pk / rv).rolling(252).median(), bear=bear.reindex(x.index).fillna(False)))
g = lambda k, d, c: bool(F[k][c].get(d, False))
base = lambda k, d: (0.40, 7 if g(k, d, "hv") else 30, 70)
reg = lambda f: lambda k, d: (0.25, 30, 60) if g(k, d, "bear") else f(k, d)
ivx = lambda k, d: (0.40, 7 if g(k, d, "hiv") else 30, 70)
V = {"base": base, "regime defensive": reg(base), "regime defensive + ivol expiry": reg(ivx)}
res = {}
for u, nm_ in (("old 26", MAG7 + OTHERS), ("new 23", NEW)):
  adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm_}).reindex(bt.sessions)
  res[f"{u} equal weight"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
  for nm, f in V.items():
    for same in (False, True):
        e, log, inv = book(bt, nm_, 10, adapt=f, same=same)
        res[f"{u}: {nm}; {'same' if same else 'next'}"] = stats(e) | dict(assigned=sum(1 for l in log if l[2] == "assigned"), invested=inv)
_tmp = str("engine/reports/mag7_rotation/book_adapt_oos.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/book_adapt_oos.csv")
