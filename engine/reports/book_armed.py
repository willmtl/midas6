"""Exit: RSI(14) crosses DOWN its signal while RSI >= 50 -> close the name (buy back the short, sell the shares), move on.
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
def rule(k, d):
    x = X[k]
    if x.bear.get(d, False):
        return 0.25, 30, 60
    return (0.25, 30, 70) if x.sdn.get(d, False) else (0.40, 7 if x.hv.get(d, False) else 30, 70)
cross = {k: (x.rsi < x.sg) & (x.rsi.shift() >= x.sg.shift()) for k, x in X.items()}
ex = lambda lo: {k: cross[k] & (X[k].rsi >= lo) for k in U}
never = {k: pd.Series(False, X[k].index) for k in U}
V = {"current rule (no exit)": dict(),
     "touched 70, then exit all on cross-down >=50": dict(exit=ex(50), exit_armed=70),
     "touched 70, then exit all on cross-down >=50, in profit": dict(exit=ex(50), exit_armed=70, exit_profit=True),
     "touched 70, then exit shares+calls on cross-down >=50, in profit": dict(exit=ex(50), exit_armed=70, exit_profit=True, exit_puts=False),
     "touched 70, then exit all on cross-down >=50, in profit, no calls": dict(exit=ex(50), exit_armed=70, exit_profit=True, calls=never)}
res = {}
for u, nm_ in (("old 26", MAG7 + OTHERS), ("new 23", NEW)):
    adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm_}).reindex(bt.sessions)
    res[f"{u} equal weight"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
    for nm, kw in V.items():
        for same in (False, True):
            e, log, inv = book(bt, nm_, 10, adapt=rule, same=same, **kw)
            res[f"{u}: {nm}; {'same' if same else 'next'}"] = stats(e) | {c: sum(1 for l in log if l[2] == c) for c in ("put", "assigned", "called away", "sold", "exit", "exit loss")} | dict(invested=inv)
            print(list(res)[-1], flush=True)
_tmp = str("engine/reports/mag7_rotation/book_exit_armed.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/book_exit_armed.csv")
