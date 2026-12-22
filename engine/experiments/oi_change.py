"""Option open-interest changes (Fodor, Krieger & Doran 2011, JBF "Do option open-interest changes foreshadow future
equity returns?"): a rise in call open interest relative to put open interest foreshadows higher returns. QQQ / SPY
open interest (data.open_interest, DTE <= 60, 2020-2026, OCC count as of each session's open, so known before the
trade). Expiries make OI levels jump, so the signal is the call share of OI, C / (C + P), and its 5-day change.
Slope t of the next 5-day return on the change [all | <=2022 | 2023+]; book: long the ETF from the close when the
5-day change > 0, else cash, 1 bp per switch, vs buy-and-hold. Also a volume version (call share of option volume,
data.chain_eod) for comparison.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/oi_change.py"""
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def share(df, col):
    g = df.groupby(['date', 'right'])[col].sum().unstack()
    g.columns = [str(k).upper()[0] for k in g.columns]
    return g.C / (g.C + g.P)


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2022'], x['2023':]))


for tk in ('QQQ', 'SPY'):
    oi = pd.concat(data.open_interest(tk, y) for y in range(2020, 2027))
    vo = pd.concat(data.chain_eod(tk, y) for y in range(2020, 2027))
    if tk == 'QQQ':
        print('OI columns', list(oi.columns), '| EOD columns', list(vo.columns))
    c = data.bars(tk, '2019-06-01').adj_close
    nxt = c.pct_change().shift(-1)
    f5 = c.shift(-5) / c - 1
    print(f"\n{tk}  [all | <=2022 | 2023+]\n  buy-and-hold             {show(nxt['2020':].dropna())}")
    for lab, s in (('OI call share', share(oi, 'open_interest')), ('volume call share', share(vo, 'volume'))):
        s = s.reindex(c.index)
        if lab.startswith('volume'):   # the day's option volume is final only after the 16:00 close: usable from the next close
            s = s.shift()
        d5 = s - s.shift(5)
        d = pd.DataFrame({'x': d5, 'y': f5}).dropna()
        ts = ' | '.join(f"{tstat(z.x, z.y) / 5 ** .5:+.1f}" for z in (d, d[:'2022'], d['2023':]))   # overlapping 5-day windows: t / sqrt(5) (rough)
        print(f"  {lab}: mean {s.mean():.2f}; slope t of next 5d return on 5d change {ts} (overlapping, n {len(d)})")
        pos = (d5 > 0).astype(float)
        print(f"    long when change > 0     {show((pos * nxt - COST * pos.diff().abs())['2020':].dropna())}  in {pos['2020':].mean():.0%}")
        pos = (d5 < 0).astype(float)
        print(f"    long when change < 0     {show((pos * nxt - COST * pos.diff().abs())['2020':].dropna())}")
