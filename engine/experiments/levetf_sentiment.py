"""Leveraged ETF trading as retail sentiment (Cheng & Madhavan 2009 on leveraged ETF dynamics; bull/bear leveraged ETF
volume as a crowd-positioning gauge, e.g. the "SQQQ/TQQQ volume ratio" in trader lore): heavy trading in the 3x
inverse fund relative to the 3x long fund marks fear, which a contrarian buys. Bear share = SQQQ dollar volume /
(TQQQ + SQQQ dollar volume), SPXU / (UPRO + SPXU) for SPY, and long-VIX UVXY / (SVXY + UVXY) against both; z-score against its trailing 60-day mean / sd. Slope t
of the next 5- and 21-day QQQ / SPY return on z [all | <=2021 | 2022+] (overlapping: Newey-West t, lag h), and a book:
long the index from the close when z > 1 (fear) for 5 days, else cash, and the reverse; 1 bp per switch, vs
buy-and-hold; and long except in the 5 days after z < -1 (greed).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/levetf_sentiment.py"""
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4


def tstat(x, y, lag):   # OLS slope t, Newey-West SE over `lag` (overlapping h-day forward returns; as iv_skew.nw_t)
    x, y = x.values - x.values.mean(), y.values - y.values.mean()
    b = (x @ y) / (x @ x)
    u = x * (y - b * x)
    s = u @ u + 2 * sum((1 - k / (lag + 1)) * (u[k:] @ u[:-k]) for k in range(1, lag + 1))
    return b / (np.sqrt(s) / (x @ x))


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for ix, bull, bear in (('QQQ', 'TQQQ', 'SQQQ'), ('SPY', 'UPRO', 'SPXU'), ('QQQ', 'SVXY', 'UVXY'), ('SPY', 'SVXY', 'UVXY')):
    dv = {tk: (lambda b: b.close * b.volume)(data.bars(tk, '2016-01-01')) for tk in (bull, bear)}
    sh = (dv[bear] / (dv[bull] + dv[bear])).dropna()
    z = (sh - sh.rolling(60).mean().shift()) / sh.rolling(60).std().shift()
    c = data.bars(ix, '2016-01-01').adj_close.reindex(z.index)
    nxt = c.pct_change().shift(-1)
    print(f"\n{ix} {bear}/{bull} ({bear} share mean {sh.mean():.2f})  [all | <=2021 | 2022+]")
    for h in (5, 21):
        d = pd.DataFrame({'x': z, 'y': c.shift(-h) / c - 1}).dropna()['2017':]
        print(f"  slope t next {h:2d}d on z: " + ' | '.join(f"{tstat(s.x, s.y, h):+.1f}" for s in (d, d[:'2021'], d['2022':])))
    print(f"  buy-and-hold          {show(nxt['2017':].dropna())}")
    for lab, m in (('fear z > 1', z > 1), ('greed z < -1', z < -1)):
        pos = m.astype(float).rolling(5).max()
        print(f"  long 5d after {lab:12s} {show((pos * nxt - COST * pos.diff().abs())['2017':].dropna())}  in {pos['2017':].mean():.0%}")
    pos = 1 - (z < -1).astype(float).rolling(5).max()
    print(f"  long except 5d after greed  {show((pos * nxt - COST * pos.diff().abs())['2017':].dropna())}  in {pos['2017':].mean():.0%}")
