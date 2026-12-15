"""CHECKS ON THE WEEKLY HEIKIN ASHI PUT GATE (wheel_ha.py part 3).
1. Fair leverage: base and simple put filters at the same lev 1.25/1.5, random weekly gates with the same red share (placebo).
2. Year-by-year returns.
3. Same gate on the SPY and IWM wheels.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_ha_check.py"""
import dataclasses
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
CAP = 208623

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ", "IWM")), "2020-03-02")


def run(tk, puts=None, lev=1.0):
    return wheel(bt, tk, rules(bt, tk)["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=puts, lev=lev)[0]


def row(e):
    s = stats(e)
    return dict(cagr=s["cagr"] * 100, sharpe=s["sharpe"], max_dd=s["max_dd"] * 100, c2020_22=s["cagr 2020-22"] * 100, c2023=s["cagr 2023+"] * 100)


def red(tk, n):
    x, b = bt.t[tk].ind, bt.t[tk].bars
    return ind.weekly_ha(b.adj_open, b.adj_high, b.adj_low, x.adj, n) <= 0


x, b = bt.t["QQQ"].ind, bt.t["QQQ"].bars
wk = x.index.to_period("W")
wr = (x.adj.groupby(wk).last() < b.adj_open.groupby(wk).first()).shift(1, fill_value=False)
wcandle = wr.reindex(wk).set_axis(x.index)  # last full week red
gates = {"none": None, "HA w4 red": red("QQQ", 4), "HA w6 red": red("QQQ", 6), "below EMA50": x.adj < ind.ema(x.adj, 50),
         "RSI14 < 50": ind.rsi(x.adj) < 50, "isortino < 0": x.isortino < 0, "last week red": wcandle,
         "HA d3 red": ind.weighted_ha(b.adj_open, b.adj_high, b.adj_low, x.adj, 3) <= 0}
res, eq = {}, {}
for name, g in gates.items():
    for lev in (1.0, 1.25, 1.5):
        eq[f"{name}, lev {lev}"] = e = run("QQQ", None if g is None else g.astype(bool), lev)
        res[f"{name}, lev {lev}"] = row(e)
# placebo: random weekly gates with the w4 red share, whole weeks like the real gate
share = gates["HA w4 red"].mean()
weeks = wk.unique()
for seed in range(10):
    g = pd.Series(np.random.default_rng(seed).random(len(weeks)) < share, weeks).reindex(wk).set_axis(x.index)
    res[f"random weeks {share:.0%} seed {seed}, lev 1.5"] = row(run("QQQ", g, 1.5))
print("== 1  QQQ wheel put filters at equal leverage, 2020-03 on ==")
df = pd.DataFrame(res).T
print(df.round(2).to_string())
print("random lev 1.5 median / max sharpe:", df.filter(like="random", axis=0).sharpe.median().round(2), df.filter(like="random", axis=0).sharpe.max().round(2))

print("\n== 2  year-by-year % ==")
pick = ["none, lev 1.0", "none, lev 1.5", "HA w4 red, lev 1.0", "HA w4 red, lev 1.5", "HA w6 red, lev 1.5"]
print(pd.DataFrame({k: eq[k].resample("YE").last().pct_change().fillna(eq[k].resample("YE").last().iloc[0] / CAP - 1) * 100
                    for k in pick}).set_axis(range(2020, 2020 + len(eq[pick[0]].resample("YE").last()))).round(1).to_string())

print("\n== 3  SPY and IWM wheels with the gate ==")
res = {}
for tk in ("SPY", "IWM"):
    for n in (None, 4, 6):
        for lev in (1.0, 1.5):
            res[f"{tk} {'none' if n is None else f'HA w{n} red'}, lev {lev}"] = row(run(tk, None if n is None else red(tk, n), lev))
print(pd.DataFrame(res).T.round(2).to_string())
