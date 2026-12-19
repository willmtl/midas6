"""Best high + targets, the standard exit view for every swing study.
Buy the open of day i+1; over the next H days: best high (hindsight) and, per target, did the high reach it before any
low reached the stop (tradable; a day touching both counts as stopped)."""
import numpy as np
import pandas as pd

TG = (.1, .2, .3, .4)


def exits(o, h, l, i, H, stop=-.2, tg=TG):
    e = o[i + 1]
    hh, ll = h[i + 1:i + H + 1] / e - 1, l[i + 1:i + H + 1] / e - 1
    k = np.flatnonzero(ll <= stop)
    pre = hh[:k[0]] if len(k) else hh
    return (hh.max() * 100, *(100. * (pre.size > 0 and pre.max() >= g) for g in tg))


def cols(tg=TG):
    return ["best"] + [f"+{g:.0%}" for g in tg]


def table(df, by, tg=TG):
    """median best high and % hitting each target before the stop, per group"""
    g = df.groupby(by, sort=False)
    return pd.concat([g.size().rename("n"), g["best"].median().rename("best high med"), g[cols(tg)[1:]].mean()], axis=1).round(0)
