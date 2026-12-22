"""Combinations: the half-invested filters (weekly RSI over its EMA, Sortino rising) with 5 slots or as a put-delta switch,
the RSI>=70-and-Sortino-under call rule with Sortino ranks, weekly x Sortino gates. Also writes yearly returns (walk-forward).
Was: rolling Sortino (isortino = DD score of SPY-residual returns, its EMA(7) signal, its RSI and RSI signal) in every role: put gate, call trigger, ranking.
Was: weekly RSI(14) vs its EMA(14) (weekly close, value known at Friday's close, carried through the next week) as a filter on the current rule.
Was: exit: RSI(14) crosses DOWN its signal while RSI >= 50 -> close the name (buy back the short, sell the shares), move on.
Current rule otherwise (cross-down <50 puts, regime/ADX-defensive puts, RSI>=70 calls, resell)."""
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
X = {}
for k in U:
    x, b = bt.t[k].ind, bt.t[k].bars
    rv = x.adj.pct_change().rolling(20).std()
    m = ind.dmi(b.adj_high, b.adj_low, b.adj_close)
    X[k] = pd.DataFrame(dict(rsi=x.rsi, sg=x.rsi_sig, hv=rv > rv.rolling(252).median(), bear=bear.reindex(x.index).fillna(False),
                             sdn=(m.adx > 25) & (m.mdi > m.pdi)))
    X[k]["srise"] = (x.isortino.diff() > 0).reindex(x.index).fillna(False).astype(bool)
    wc = x.adj.resample("W-FRI").last().dropna(); wr = ind.rsi(wc)
    X[k]["wup"] = (wr > ind.ema(wr, 14)).reindex(x.index, method="ffill").fillna(False).astype(bool)
def rule(k, d, col=None):
    x = X[k]
    if col and not x[col].get(d, True):
        return (0.25, 30, 60 if x.bear.get(d, False) else 70)
    if x.bear.get(d, False):
        return 0.25, 30, 60
    return (0.25, 30, 70) if x.sdn.get(d, False) else (0.40, 7 if x.hv.get(d, False) else 30, 70)
cross = {k: (x.rsi < x.sg) & (x.rsi.shift() >= x.sg.shift()) for k, x in X.items()}
ex = lambda lo: {k: cross[k] & (X[k].rsi >= lo) for k in U}
never = {k: pd.Series(False, X[k].index) for k in U}
sig = {k: cross[k] & (X[k].rsi < 50) for k in U}
I = {k: bt.t[k].ind for k in U}
g = lambda f: {k: sig[k] & f(I[k]).reindex(X[k].index).fillna(False) for k in U}
c = lambda f: {k: f(I[k]).reindex(X[k].index).fillna(False) for k in U}
rsi70 = lambda x: x.rsi >= 70
cr = {k: ((X[k].rsi >= 70) | (X[k].bear & (X[k].rsi >= 60))) & (I[k].isortino < I[k].isortino_sig).reindex(X[k].index).fillna(False) for k in U}
G = lambda f: {k: sig[k] & f(X[k]) for k in U}
V = {"current rule": dict(),
     "weekly over gate, 5 slots": dict(entry=G(lambda x: x.wup), slots=5),
     "Sortino rising gate, 5 slots": dict(entry=G(lambda x: x.srise), slots=5),
     "weekly under: 0.25d 30d put (switch)": dict(adapt=lambda k, d: rule(k, d, "wup")),
     "Sortino falling: 0.25d 30d put (switch)": dict(adapt=lambda k, d: rule(k, d, "srise")),
     "calls RSI>=70 & Sortino under signal, rank Sortino RSI": dict(calls=cr, rank={k: I[k].isortino_rsi for k in U}),
     "calls RSI>=70 & Sortino under signal, rank Sortino signal": dict(calls=cr, rank={k: I[k].isortino_sig for k in U}),
     "weekly over AND Sortino rising gate, 5 slots": dict(entry=G(lambda x: x.wup & x.srise), slots=5),
     "weekly over OR Sortino rising gate": dict(entry=G(lambda x: x.wup | x.srise)),
     "weekly over gate, 5 slots, calls RSI>=70 & Sortino under": dict(entry=G(lambda x: x.wup), slots=5, calls=cr)}
res, EQ = {}, {}
for u, nm_ in (("old 26", MAG7 + OTHERS), ("new 23", NEW)):
    adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm_}).reindex(bt.sessions)
    res[f"{u} equal weight"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
    for nm, kw in V.items():
        for same in (False, True):
            e, log, inv = book(bt, nm_, same=same, **{"slots": 10, "adapt": rule, **kw})
            EQ[f"{u}: {nm}; {'same' if same else 'next'}"] = e
            res[f"{u}: {nm}; {'same' if same else 'next'}"] = stats(e) | {c: sum(1 for l in log if l[2] == c) for c in ("put", "assigned", "called away", "sold", "exit", "exit loss")} | dict(invested=inv)
            print(list(res)[-1], flush=True)
_tmp = str("engine/reports/mag7_rotation/book_combo.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/book_combo.csv")
def yearly(e):
    e = pd.Series(e); e.index = pd.to_datetime(e.index); y = e.resample("YE").last()
    return y.pct_change().fillna(y.iloc[0] / e.iloc[0] - 1)
_tmp = str("engine/reports/mag7_rotation/book_combo_years.csv") + ".tmp"
pd.DataFrame({k: yearly(e) for k, e in EQ.items()}).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/book_combo_years.csv")
