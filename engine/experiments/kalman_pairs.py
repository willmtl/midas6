"""Kalman-filter pairs (Chan 2013, "Algorithmic Trading: Winning Strategies and Their Rationale", ch. 3, EWA/EWC
example): y = beta x + alpha with beta, alpha a random walk (delta 1e-4, Ve 1e-3 on prices as in the book); the
one-step forecast error e and its variance Q give the z-score e / sqrt(Q). Long the spread (y - beta x) when
z < -1, short when z > 1, exit when z crosses 0. Daily closes 2017-2026 (data.bars adj_close), the book's pairs plus
a few classic ETF pairs; 2 bp per unit traded on each leg. Return on gross exposure (|y| + |beta x|), CAGR / Sharpe
[all | <=2021 | 2022+]. Sensitivity: env DELTA, VE, ENTRY.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/kalman_pairs.py"""
import numpy as np
import pandas as pd
from engine import data

PAIRS = [('EWA', 'EWC'), ('GDX', 'GLD'), ('EWC', 'EWA'), ('XLE', 'USO'), ('QQQ', 'SPY'), ('IWM', 'SPY'), ('XLK', 'SMH'), ('EWZ', 'EWW')]
import os
COST, DELTA, VE, ENTRY = 2e-4, *(float(os.environ.get(k, d)) for k, d in (('DELTA', 1e-4), ('VE', 1e-3), ('ENTRY', 1)))


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print("[all | <=2021 | 2022+]")
for ya, xa in PAIRS:
    p = pd.DataFrame({'y': data.bars(ya, '2016-06-01').adj_close, 'x': data.bars(xa, '2016-06-01').adj_close}).dropna()
    th, P, Vw = np.zeros(2), np.zeros((2, 2)), DELTA / (1 - DELTA) * np.eye(2)
    z, beta = np.full(len(p), np.nan), np.full(len(p), np.nan)
    for t, (y, x) in enumerate(p[['y', 'x']].values):
        F = np.array([x, 1.0])
        R = P + Vw
        Q = F @ R @ F + VE
        e = y - F @ th
        K = R @ F / Q
        z[t], beta[t] = e / np.sqrt(Q), th[0]   # prior beta, known before today's close is seen
        th, P = th + K * e, R - np.outer(K, F) @ R
    pos, s = np.zeros(len(p)), 0
    for t in range(len(p)):
        if s == 0 and z[t] < -ENTRY: s = 1
        elif s == 0 and z[t] > ENTRY: s = -1
        elif (s == 1 and z[t] >= 0) or (s == -1 and z[t] <= 0): s = 0
        pos[t] = s
    b = pd.Series(beta, p.index)
    wy, wx = pd.Series(pos, p.index), -pd.Series(pos, p.index) * b * p.x / p.y   # $ per $ of y
    gross = (wy.abs() + wx.abs()).replace(0, np.nan)
    ry, rx = p.y.pct_change().shift(-1), p.x.pct_change().shift(-1)
    pnl = ((wy * ry + wx * rx) / gross).fillna(0) - COST * (wy.diff().abs() + wx.diff().abs()).fillna(0) / gross.ffill().fillna(1)
    pnl = pnl['2017':].iloc[:-1]
    print(f"  {ya}/{xa}: {show(pnl)}  in {(wy['2017':] != 0).mean():.0%}")
