"""r/algotrading pairs trading: z = (log(A/B) - its 60-day mean) / 60-day std; short the spread when z > 2, long when
z < -2, out when |z| < 0.5 (also 1.5 / 0 and 2.5 / 0.5). Dollar-neutral, half the book in each leg, signal at the close,
next close-to-close, 1 bp a side per leg traded. Columns IS 2017-2021 | OOS 2022+, plus the equal-weight book of all pairs.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/pairs_reddit.py"""
import numpy as np
import pandas as pd
from engine import data

PAIRS = ('KO PEP', 'XOM CVX', 'V MA', 'HD LOW', 'GLD GDX', 'GLD SLV', 'JPM BAC', 'MSFT AAPL', 'GOOGL META', 'UNH CVS',
         'WMT COST', 'MCD YUM', 'SPY QQQ', 'XLE USO', 'EWA EWC', 'T VZ', 'UPS FDX', 'MS GS')
COST, N = 1e-4, 60


def state(z, ent, ex):
    pos = pd.Series(np.where(z > ent, -1.0, np.where(z < -ent, 1.0, np.where(z.abs() < ex, 0.0, np.nan))), z.index)
    return pos.ffill().fillna(0)


def show(x):
    s = x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0
    return f"Shp {s:+5.2f} CAGR {((1 + x).prod() ** (252 / len(x)) - 1) * 100:+5.1f}%"


books = {}
for pair in PAIRS:
    a, b = pair.split()
    px = pd.DataFrame({t: data.bars(t, start='2016-12-01')['adj_close'] for t in (a, b)}).dropna()
    r = px.pct_change().fillna(0)
    lr = np.log(px[a] / px[b])
    z = (lr - lr.rolling(N).mean()) / lr.rolling(N).std()
    line = f"{pair:11s}"
    for ent, ex in ((2, .5), (1.5, 0), (2.5, .5)):
        pos = state(z, ent, ex)
        x = pos.shift().fillna(0) * .5 * (r[a] - r[b]) - pos.diff().abs().fillna(0) * COST
        books.setdefault((ent, ex), []).append(x)
        line += f" | {ent}/{ex} IS {show(x[:'2021'])} OOS {show(x['2022':])}"
    print(line)
for k, xs in books.items():
    x = pd.concat(xs, axis=1).fillna(0).mean(axis=1)
    print(f"book {k}: IS {show(x[:'2021'])} | OOS {show(x['2022':])} | corr to SPY "
          f"{x.corr(data.bars('SPY', start='2016-12-01')['adj_close'].pct_change()):+.2f}")
