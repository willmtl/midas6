"""49-name book (book_chart.py rules, 10 slots, hold-under, next fills): take assignment vs roll the ITM put the session
before expiry (buy back at the ask, sell ~.25 delta ~35 DTE at the bid), at most 1 / 3 / unlimited rolls per position.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/book_roll.py"""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import book, MAG7, OTHERS
from engine.experiments.wheel import stats, HALVES
U = MAG7 + OTHERS + tuple(open("engine/reports/top50_new.txt").read().split())
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + U), "2020-03-02", end="2026-12-18")   # pinned: the chain cache ends there
bear = bt.regime.isin(("bear", "strong_bear"))
X, I = {}, {k: bt.t[k].ind for k in U}
for k in U:
    x, b = I[k], bt.t[k].bars
    rv = x.adj.pct_change().rolling(20).std()
    m = ind.dmi(b.adj_high, b.adj_low, b.adj_close)
    X[k] = pd.DataFrame(dict(rsi=x.rsi, hv=rv > rv.rolling(252).median(), bear=bear.reindex(x.index).fillna(False), sdn=(m.adx > 25) & (m.mdi > m.pdi)))
def rule(k, d):
    x = X[k]
    if x.bear.get(d, False):
        return 0.25, 30, 60
    return (0.25, 30, 70) if x.sdn.get(d, False) else (0.40, 7 if x.hv.get(d, False) else 30, 70)
cr = {k: ((X[k].rsi >= 70) | (X[k].bear & (X[k].rsi >= 60))) & (I[k].isortino < I[k].isortino_sig).reindex(X[k].index).fillna(False) for k in U}
res = {}
for nm, kw in (("book_current", {}), ("book_new", dict(calls=cr, rank={k: I[k].isortino_sig for k in U}))):
    for r in (0, 1, 3, 99):
        e, log, inv = book(bt, U, 10, adapt=rule, hold_under=True, roll=r, **kw)
        a = e.attrs; tot = e.iloc[-1] - e.iloc[0]
        res[f"{nm} {'assignment' if not r else f'roll x{r}'}"] = {m: round(v * (1 if m == 'sharpe' else 100), 2) for m, v in stats(e).items()} | {
            f"cagr {h}": round(stats(pd.concat([e[e.index < a_].iloc[-1:], e[a_:b_]]))["cagr"] * 100, 2) for h, (a_, b_) in HALVES.items()} | {
            ev: sum(1 for l in log if l[2] == ev) for ev in ("put", "rolled", "assigned", "call", "called away", "sold")} | {
            "shares %": round(a["shares"] / e.iloc[0] * 100), "interest %": round(a["interest"] / e.iloc[0] * 100),
            "options %": round((tot - a["interest"] - a["shares"]) / e.iloc[0] * 100), "invested": round(inv, 2)}
        print(list(res)[-1], res[list(res)[-1]], flush=True)
df = pd.DataFrame(res).T
df.to_csv("engine/reports/book_roll.csv"); pd.set_option("display.width", 250); print(df.to_string())
