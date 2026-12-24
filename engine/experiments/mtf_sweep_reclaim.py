"""Tom Vorwald, "How to Find the Perfect Entry! (Multi-Timeframe Strategy)" (YouTube 7vVlKQRJ4lE): mark daily levels, then
on 5-minute bars take a "short spike below the level and back up" as a long, and "acceptance below" as a short to the
next level. Tested on QQQ / SPY 5-minute bars, the prior day's low / high as the daily level, 1x, 1 bp a side,
one trade per setup per day, out at the close. Halves <2021 | 2021+, plus the mean without the 5 best trades.
 reclaim PDL long  - open above the prior low, a bar trades below it, a later bar closes back above: buy that close.
 accept PDL short  - open above the prior low, two straight 5-minute closes below it: short the second close.
 reclaim PDH short / accept PDH long - the mirror at the prior high.
 Daily context ("top-down"): each setup also split by prior close above / below its 50-day average.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/mtf_sweep_reclaim.py"""
import numpy as np
import pandas as pd
from engine.experiments.orb import bars5

COST = 1e-4


def first_after(mask, start):
    idx = np.flatnonzero(mask[start:])
    return start + idx[0] if len(idx) else None


def setups(g, ph, pl):
    if len(g) < 70 or g.index[0].strftime('%H:%M') != '09:30':
        return {}
    cl, lo, hi = g.close.values, g.low.values, g.high.values
    c, last = cl[-1], len(g) - 7  # no entries in the last 30 minutes
    out = {}
    if g.open.iloc[0] > pl:
        s = first_after(lo < pl, 0)
        if s is not None and s < last:
            r = first_after(cl > pl, s)
            if r is not None and r < last:
                out['reclaim PDL long'] = c / cl[r] - 1 - 2 * COST
        a = first_after((cl[1:] < pl) & (cl[:-1] < pl), 0)
        if a is not None and a + 1 < last:
            out['accept PDL short'] = 1 - c / cl[a + 1] - 2 * COST
    if g.open.iloc[0] < ph:
        s = first_after(hi > ph, 0)
        if s is not None and s < last:
            r = first_after(cl < ph, s)
            if r is not None and r < last:
                out['reclaim PDH short'] = 1 - c / cl[r] - 2 * COST
        a = first_after((cl[1:] > ph) & (cl[:-1] > ph), 0)
        if a is not None and a + 1 < last:
            out['accept PDH long'] = c / cl[a + 1] - 1 - 2 * COST
    return out


def line(x):
    x = x.dropna()
    if len(x) < 5:
        return f"n {len(x):4d}"
    ex = x.sort_values().iloc[:-5]
    return (f"n {len(x):4d} {x.mean() * 1e4:+5.1f}bp t {x.mean() / x.std() * np.sqrt(len(x)):+4.1f} "
            f"win {(x > 0).mean():.0%} ex-top5 {ex.mean() * 1e4:+5.1f}bp")


for tk in ('QQQ', 'SPY'):
    b = bars5(tk)
    days = {d: g for d, g in b.groupby(b.index.date)}
    dl = pd.DataFrame({d: (g.high.max(), g.low.min(), g.close.iloc[-1]) for d, g in days.items()},
                      index=['h', 'l', 'c']).T
    up = (dl.c > dl.c.rolling(50).mean()).shift(1)  # prior close above its 50-day average
    keys = list(days)
    rows = {d: setups(days[d], dl.h[p], dl.l[p]) for p, d in zip(keys, keys[1:])}
    df = pd.DataFrame.from_dict(rows, orient='index')
    df.index = pd.to_datetime(df.index)
    up.index = pd.to_datetime(up.index)
    up = up.reindex(df.index)
    a, z = df.index < '2021-01-01', df.index >= '2021-01-01'
    print(f"\n{tk} {df.index[0].date()}..{df.index[-1].date()}")
    for k in df.columns:
        print(f"  {k:18s} all   | {line(df[k][a])} | {line(df[k][z])}")
        for name, m in (('above 50d', up == True), ('below 50d', up == False)):
            print(f"  {'':18s} {name[:5]:5s} | {line(df[k][a & m])} | {line(df[k][z & m])}")
