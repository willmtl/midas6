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
V = {"base (RV expiry)": base,
     "ivol expiry": lambda k, d: (0.40, 7 if g(k, d, "hiv") else 30, 70),
     "regime: bear 0.25d 30DTE, calls RSI>=60": lambda k, d: (0.25, 30, 60) if g(k, d, "bear") else base(k, d),
     "regime: bear 0.50d (buy the dip)": lambda k, d: (0.50, 30, 70) if g(k, d, "bear") else base(k, d),
     "regime: bear no puts": lambda k, d: (None, 30, 60) if g(k, d, "bear") else base(k, d),
     "regime: bear no calls": lambda k, d: (0.40, 7 if g(k, d, "hv") else 30, 101) if g(k, d, "bear") else base(k, d),
     "ivol high: 0.25d 7DTE, else 0.40d 30": lambda k, d: (0.25, 7, 70) if g(k, d, "hiv") else (0.40, 30, 70),
     "whipsaw (intraday/close vol high): 0.50d": lambda k, d: (0.50, 7 if g(k, d, "hv") else 30, 70) if g(k, d, "whip") else base(k, d),
     "whipsaw: no calls": lambda k, d: (0.40, 7 if g(k, d, "hv") else 30, 101) if g(k, d, "whip") else base(k, d),
     "ivol high: calls RSI>=60": lambda k, d: (0.40, 7 if g(k, d, "hv") else 30, 60 if g(k, d, "hiv") else 70)}
res = {}
for nm, f in V.items():
    for same in (False, True):
        e, log, inv = book(bt, U, 10, adapt=f, same=same)
        res[f"{nm}; {'same' if same else 'next'}"] = stats(e) | {k: sum(1 for l in log if l[2] == k) for k in ("assigned", "sold")} | dict(invested=inv)
        print(list(res)[-1], {k: round(v, 3) for k, v in res[list(res)[-1]].items()}, flush=True)
_tmp = str("engine/reports/mag7_rotation/book_adapt.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/book_adapt.csv")
