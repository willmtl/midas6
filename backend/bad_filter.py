"""Filters from bad_trades.py (market context at the signal) on the no-hindsight mix: PIT 100 playbook, idle cash in the PIT top 10 / 20
momentum book (mix_pit.py), 2018+. Skipped trades leave the slot to the book."""
import numpy as np, pandas as pd
from bad_trades import T, tails
from mix_pit import book, play, stats
from swing_portfolio import sim

FL = {"all (base)": T.r > -9, "SPY >= 5% below its 252d high": T.spy_dd <= -.05, "SPY >= 10% below its high": T.spy_dd <= -.105,
      "SPY below its 200d + 3%": T.spy_200 <= .03, "SPY below its 200d": T.spy_200 <= 0, "SPY 5d return <= 0": T.spy_r5 <= 0, "SPY 5d return <= -0.5%": T.spy_r5 <= -.005, "SPY 5d return <= -1.2%": T.spy_r5 <= -.012,
      "SPY 5d <= 0 and >= 2 signals": (T.spy_r5 <= 0) & (T.same_day >= 2),
      ">= 2 signals that day": T.same_day >= 2, ">= 2 signals or SPY >= 5% off high": (T.same_day >= 2) | (T.spy_dd <= -.05)}
per = lambda r: f"{stats(r)} | {stats(r[:'2019'])} | {stats(r['2020':'2023'])} | {stats(r['2024':])}"
B = {N: (1 + book(N)).cumprod() for N in (10, 20)}
print(f"{'':40} trades 2017-23 n bad big q10 | 2024+ ...        mix N=10: 2018+ | 2018-19 | 2020-23 | 2024+")
for lab, m in FL.items():
    g = T[m].groupby("per").apply(tails)
    tr = [q for q, ok in zip(play, m.values) if ok]   # T rows are in play order
    s = " | ".join(f"{int(g.loc[p, 'n'])} {100 * g.loc[p, 'bad']:3.0f}% {100 * g.loc[p, 'big']:3.0f}% {100 * g.loc[p, 'q10']:4.0f}%" for p in g.index)
    for N, mb in B.items():
        e = sim(tr, 10, .002, mb.index.to_series(), mb, True)[3].pct_change().fillna(0)
        print(f"{lab:40} {s if N == 10 else '':42} PIT{N}: {per(e)}")
