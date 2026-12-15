"""Academic / Quantpedia calendar effects on SPY and QQQ, 2017-2026 daily bars:
- overnight drift (hold close to next open) vs intraday (open to close), 1 bp a side each day;
- pre-FOMC drift (Lucca & Moench): the announcement day, close t-1 to close t; split by 20-day realised vol above / below
  its 1-year median (Martello & Ribeiro: drift lives in high-uncertainty periods; VIX unavailable here, realised vol stands in);
- pre-holiday effect (Quantpedia #0083): the last session before a weekday market holiday, close to close.
Event days: mean, t of the difference vs all other days, and the book (in on event days only, else T-bills).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/calendar_academic.py"""
import numpy as np
import pandas as pd
from engine import data
import re
from pathlib import Path

# importing event_straddles would run its whole option backtest: read its scheduled FOMC dates from the source
FOMC = re.search(r'FOMC = """(.*?)"""', (Path(__file__).parent / 'event_straddles.py').read_text(), re.S).group(1).split()

COST = 1e-4


def show(x):
    s = x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0
    return f"CAGR {((1 + x).prod() ** (252 / len(x)) - 1) * 100:+6.1f}% Shp {s:+.2f} DD {((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100:6.1f}%"


def event(r, mask, name):
    a, b = r[mask], r[~mask]
    t = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
    yrs = ' '.join(f"{y}:{v * 100:+.2f}" for y, v in a.groupby(a.index.year).mean().items())
    print(f"  {name:22s} n {len(a):3d} mean {a.mean() * 100:+.3f}% vs other {b.mean() * 100:+.3f}% t {t:+.2f} "
          f"win {(a > 0).mean():.0%} | {yrs}")


for tk in ('SPY', 'QQQ'):
    b = data.bars(tk, start='2016-01-01')
    adj = b.adj_close / b.close
    o, c = b.open * adj, b.adj_close
    r = c.pct_change()['2017':]
    night = (o / c.shift() - 1)['2017':] - 2 * COST
    day = (c / o - 1)['2017':] - 2 * COST
    print(f"{tk}: buy-hold {show(r)} | overnight {show(night)} | intraday {show(day)}")
    for per, sl in (('<=2021', slice(None, '2021')), ('2022+', slice('2022', None))):
        print(f"   {per}: overnight {show(night[sl])} | intraday {show(day[sl])}")
    rv = r.rolling(20).std(); hi = rv > rv.rolling(252).median()
    fomc = r.index.isin(pd.to_datetime(FOMC))
    r20 = r['2020':]; f20 = fomc[r.index >= '2020-01-01']; h20 = hi['2020':].values
    event(r20, f20, 'FOMC day (2020+)')
    event(r20, f20 & h20, 'FOMC day, high vol')
    event(r20, f20 & ~h20, 'FOMC day, low vol')
    nxt = pd.Series(r.index[1:].append(pd.DatetimeIndex([r.index[-1] + pd.offsets.BDay()])), r.index)
    pre = (nxt - pd.Series(r.index, r.index)).dt.days.gt(np.where(r.index.dayofweek == 4, 3, 1)).to_numpy(copy=True)
    pre[-1] = False
    event(r, pre, 'pre-holiday')
