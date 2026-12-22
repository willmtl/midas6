"""Rolling Sortino (isortino = DD score of SPY-residual returns, its EMA(7) signal, its RSI and RSI signal) in every role: put gate, call trigger, ranking.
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
    wc = x.adj.resample("W-FRI").last().dropna(); wr = ind.rsi(wc)
    X[k]["wup"] = (wr > ind.ema(wr, 14)).reindex(x.index, method="ffill").fillna(False)
def rule(k, d, wk=False):
    x = X[k]
    if wk and not x.wup.get(d, True):
        return 0.25, 30, 60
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
V = {"current rule": dict(),
     "puts gate: sortino > 0": dict(entry=g(lambda x: x.isortino > 0)),
     "puts gate: sortino < 0": dict(entry=g(lambda x: x.isortino < 0)),
     "puts gate: sortino over its signal": dict(entry=g(lambda x: x.isortino > x.isortino_sig)),
     "puts gate: sortino under its signal": dict(entry=g(lambda x: x.isortino < x.isortino_sig)),
     "puts gate: sortino rising (day over day)": dict(entry=g(lambda x: x.isortino.diff() > 0)),
     "puts gate: sortino RSI over its signal": dict(entry=g(lambda x: x.isortino_rsi > x.isortino_rsi_sig)),
     "puts gate: sortino RSI under its signal": dict(entry=g(lambda x: x.isortino_rsi < x.isortino_rsi_sig)),
     "calls: RSI>=70 or sortino crosses under its signal": dict(calls=c(lambda x: rsi70(x) | ((x.isortino < x.isortino_sig) & (x.isortino.shift() >= x.isortino_sig.shift())))),
     "calls: RSI>=70 and sortino under its signal": dict(calls=c(lambda x: rsi70(x) & (x.isortino < x.isortino_sig))),
     "calls: RSI>=70 or sortino < 0": dict(calls=c(lambda x: rsi70(x) | (x.isortino < 0))),
     "rank: lowest sortino first": dict(rank={k: -I[k].isortino for k in U}),
     "rank: sortino signal": dict(rank={k: I[k].isortino_sig for k in U}),
     "rank: sortino minus signal": dict(rank={k: I[k].isortino - I[k].isortino_sig for k in U}),
     "rank: sortino RSI": dict(rank={k: I[k].isortino_rsi for k in U}),
     "rank: lowest sortino RSI first": dict(rank={k: -I[k].isortino_rsi for k in U})}
res = {}
for u, nm_ in (("old 26", MAG7 + OTHERS), ("new 23", NEW)):
    adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm_}).reindex(bt.sessions)
    res[f"{u} equal weight"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
    for nm, kw in V.items():
        for same in (False, True):
            e, log, inv = book(bt, nm_, 10, same=same, **{"adapt": rule, **kw})
            res[f"{u}: {nm}; {'same' if same else 'next'}"] = stats(e) | {c: sum(1 for l in log if l[2] == c) for c in ("put", "assigned", "called away", "sold", "exit", "exit loss")} | dict(invested=inv)
            print(list(res)[-1], flush=True)
_tmp = str("engine/reports/mag7_rotation/book_sortino.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/book_sortino.csv")
