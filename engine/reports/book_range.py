"""Range rule: sideways (ADX low) -> put on RSI(14) crossing DOWN its signal near 50; holding shares -> call on RSI crossing
UP its signal near 50 while sideways (optionally also RSI>=70). 10-slot book, current put sizing (regime defensive)."""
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
    X[k] = pd.DataFrame(dict(rsi=x.rsi, sg=x.rsi_sig, adx=m.adx, hv=rv > rv.rolling(252).median(), bear=bear.reindex(x.index).fillna(False)))
base = lambda k, d: (0.25, 30, 60) if X[k].bear.get(d, False) else (0.40, 7 if X[k].hv.get(d, False) else 30, 70)
dn = lambda x: (x.rsi < x.sg) & (x.rsi.shift() >= x.sg.shift())
up = lambda x: (x.rsi > x.sg) & (x.rsi.shift() <= x.sg.shift())
def rule(adx, lo, hi, also70):
    side = lambda x: (x.adx < adx) & x.rsi.between(lo, hi)
    entry = {k: dn(x) & side(x) for k, x in X.items()}
    calls = {k: (up(x) & side(x)) | ((x.rsi >= 70) if also70 else False) for k, x in X.items()}
    return entry, calls
V = {"current rule (cross-down <50, RSI>=70 calls)": (None, None)}
for adx in (20, 25):
    for lo, hi in ((40, 60), (45, 55)):
        for also70 in (False, True):
            V[f"ADX<{adx}, RSI {lo}-{hi}, calls on cross-up{' or RSI>=70' if also70 else ''}"] = rule(adx, lo, hi, also70)
V["no ADX, RSI 40-60, calls on cross-up or RSI>=70"] = rule(999, 40, 60, True)
res = {}
for u, nm_ in (("old 26", MAG7 + OTHERS), ("new 23", NEW)):
    adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm_}).reindex(bt.sessions)
    res[f"{u} equal weight"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
    for nm, (en, ca) in V.items():
        for same in (False, True):
            e, log, inv = book(bt, nm_, 10, adapt=base, same=same, entry=en, calls=ca)
            res[f"{u}: {nm}; {'same' if same else 'next'}"] = stats(e) | {c: sum(1 for l in log if l[2] == c) for c in ("put", "assigned", "called away", "sold")} | dict(invested=inv)
            print(list(res)[-1], flush=True)
_tmp = str("engine/reports/mag7_rotation/book_range.csv") + ".tmp"
pd.DataFrame(res).T.to_csv(_tmp)
os.replace(_tmp, "engine/reports/mag7_rotation/book_range.csv")
