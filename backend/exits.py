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


def bracket(o, h, l, c, i, H, tp, sl):
    """realized return: exit at tp or sl (gap through fills at the open; stop first if both on one day), else close day H"""
    e = o[i + 1]
    hh, ll, oo = h[i + 1:i + H + 1], l[i + 1:i + H + 1], o[i + 1:i + H + 1]
    up, dn = np.flatnonzero(hh >= e * (1 + tp)), np.flatnonzero(ll <= e * (1 + sl))
    if dn.size and (not up.size or dn[0] <= up[0]):
        return min(sl, oo[dn[0]] / e - 1)
    return max(tp, oo[up[0]] / e - 1) if up.size else c[i + H] / e - 1


def ride(o, h, l, c, rs, i, n=63, tp=None, sl=None, rx=None):
    """exit price and day: stop, then target (gaps fill at the open; stop first on a day touching both), RSI(14) close, else day n"""
    e = o[i + 1]
    for j in range(i + 1, i + n + 1):
        if sl and l[j] <= e * (1 + sl):
            return min(e * (1 + sl), o[j]), j
        if tp and h[j] >= e * (1 + tp):
            return max(e * (1 + tp), o[j]), j
        if rx and rs[j] > rx:
            return c[j], j
    return c[i + n], i + n


def cols(tg=TG):
    return ["best"] + [f"+{g:.0%}" for g in tg]


def table(df, by, tg=TG):
    """median best high and % hitting each target before the stop, per group"""
    g = df.groupby(by, sort=False)
    return pd.concat([g.size().rename("n"), g["best"].median().rename("best high med"), g[cols(tg)[1:]].mean()], axis=1).round(0)



def days(o, h, l, i, H, tp, sl):
    """sessions held under bracket()"""
    e, x = o[i + 1], np.flatnonzero((h[i + 1:i + H + 1] >= o[i + 1] * (1 + tp)) | (l[i + 1:i + H + 1] <= o[i + 1] * (1 + sl)))
    return x[0] + 1 if x.size else H
