"""ADX / +DI / -DI (daily, 14) as inputs on the book (10 slots, current rule = regime defensive). Split universes."""
import os
import dataclasses
import pandas as pd
from engine import indicators as ind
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
    m = ind.dmi(b.adj_high, b.adj_low, b.adj_close)
    F[k] = pd.DataFrame(dict(hv=rv > rv.rolling(252).median(), bear=bear.reindex(x.index).fillna(False),
                             sup=(m.adx > 25) & (m.pdi > m.mdi), sdn=(m.adx > 25) & (m.mdi > m.pdi), dn=m.mdi > m.pdi,
                             weak=m.adx < 20))
g = lambda k, d, c: bool(F[k][c].get(d, False))
base = lambda k, d: (0.25, 30, 60) if g(k, d, "bear") else (0.40, 7 if g(k, d, "hv") else 30, 70)
def mod(put=None, call=None):                     # put/call: {flag: value} applied over base, first match wins
    def f(k, d):
        dl, days, ob = base(k, d)
        for c, v in (put or {}).items():
            if g(k, d, c):
                dl, days = v; break
        for c, v in (call or {}).items():
            if g(k, d, c):
                ob = v; break
        return dl, days, ob
    return f
V = {"base (current rule)": base,
     "strong down (ADX>25, -DI>+DI): no put": mod(put={"sdn": (None, 30)}),
     "strong down: 0.25d 30DTE put": mod(put={"sdn": (0.25, 30)}),
     "strong up (ADX>25, +DI>-DI): 0.50d put": mod(put={"sup": (0.50, 30)}),
     "strong up: no calls": mod(call={"sup": 101}),
     "-DI>+DI: calls at RSI>=60": mod(call={"dn": 60}),
     "ADX<20 (range): 0.40d 7DTE put": mod(put={"weak": (0.40, 7)}),
     "combo: up 0.50d no calls, strong down no put": mod(put={"sup": (0.50, 30), "sdn": (None, 30)}, call={"sup": 101})}
res = {}
for u, nm_ in (("old 26", MAG7 + OTHERS), ("new 23", NEW)):
    adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm_}).reindex(bt.sessions)
    res[f"{u} equal weight"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
    for nm, f in V.items():
        for same in (False, True):
            e, log, inv = book(bt, nm_, 10, adapt=f, same=same)
            res[f"{u}: {nm}; {'same' if same else 'next'}"] = stats(e) | dict(assigned=sum(1 for l in log if l[2] == "assigned"), invested=inv)
            print(list(res)[-1], flush=True)
_tmp = str("engine/reports/mag7_rotation/book_dmi.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/book_dmi.csv")
