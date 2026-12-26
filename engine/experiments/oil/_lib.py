"""Shared helpers for the oil option studies: 15:50 chains, spot from put-call parity, Black-Scholes put delta, trade stats."""
import glob
import numpy as np
import pandas as pd
from math import erf
from engine import data

FEE = 0.0065   # $0.65 per contract per leg, per share
ncdf = lambda x: .5 * (1 + erf(x / 2 ** .5))


def chains(tk, y0=2020, y1=2026):
    out = []
    for y in range(y0, y1 + 1):
        fs = sorted(f for f in glob.glob(f'engine/.cache/chain_1550/{tk}/{y}*.parquet') if 'dte' not in f)
        if fs:
            out.append(pd.read_parquet(fs[-1]))
    c = pd.concat(out, ignore_index=True)
    c['date'] = pd.to_datetime(c.date).dt.normalize(); c['expiration'] = pd.to_datetime(c.expiration).dt.normalize()
    c = c[(c.bid >= 0) & (c.ask > 0) & (c.ask >= c.bid)]
    return dict(tuple(c.groupby('date')))


def closes(tk):
    b = data.bars(tk, '2019-01-01')
    s = b.close.astype(float); s.index = pd.to_datetime(s.index).normalize()   # unadjusted close: options settle on it
    return s


def split_factor(tk, d0, d1):
    """shares per old share for splits executed in (d0, d1]: a contract opened at d0 settles on close x factor"""
    sp = data.splits(tk); f = 1.
    for _, x in sp.iterrows():
        if d0 < pd.Timestamp(x.execution_date) <= d1:
            f *= x.split_to / x.split_from
    return f


def spot(c):
    """15:50 spot from parity on the nearest expiry: strike where |call mid - put mid| is smallest, S = K + C - P."""
    e = c[c.expiration == c.expiration.min()]
    m = e.assign(mid=(e.bid + e.ask) / 2).pivot_table(index='strike', columns='right', values='mid')
    if not {'C', 'P'} <= set(m.columns):
        return np.nan
    m = m.dropna()
    if not len(m):
        return np.nan
    k = (m.C - m.P).abs().idxmin()
    return k + m.C[k] - m.P[k]


def put_delta(px, S, K, T, r=0.):
    """Black-Scholes put delta from the option's mid (IV solved first); nan if price is outside no-arbitrage bounds."""
    d1 = lambda v: (np.log(S / K) + (r + v * v / 2) * T) / (v * T ** .5)
    f = lambda v: K * np.exp(-r * T) * ncdf(-d1(v) + v * T ** .5) - S * ncdf(-d1(v)) - px
    lo, hi = 1e-3, 5.
    if not f(lo) < 0 < f(hi):
        return np.nan
    for _ in range(60):   # bisection: put price rises with vol
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return -ncdf(-d1(lo))


def stats(r, lbl, w=40):
    """Per-trade stats, never just the mean: n, median, mean, hit, sum, mean without the top 5, 5% tail, worst."""
    r = np.asarray(r, float); r = r[~np.isnan(r)]
    if len(r) < 3:
        return f"{lbl:{w}s} n {len(r)}"
    s = np.sort(r)
    return (f"{lbl:{w}s} n {len(r):4d} | med {np.median(r):+.2%} mean {r.mean():+.2%} hit {(r > 0).mean():4.0%} sum {r.sum():+7.1%} "
            f"| ex top5 mean {s[:-5].mean():+.2%} | q05 {np.quantile(r, .05):+.2%} worst {s[0]:+.2%}")
