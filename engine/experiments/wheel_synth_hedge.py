"""Tail-hedge overlay on the synthetic 1999+ QQQ wheel (wheel_synth_crash.py, calls on down days): on every 21st session
buy puts `otm` below spot with 90 days left on `ratio` x equity of notional, sold 21 sessions later. Black-Scholes at
VXN x h, with h (skew + spread) calibrated so the 2020-03..2026 hedge costs the wheel what the real 10% OTM 90-day x0.5
overlay cost on real chains (31.31 -> 29.81 CAGR, wheel_tail_hedge.py). The hedge's daily mark change, as a share of
equity at purchase, is added to the wheel's daily return."""
import numpy as np
import pandas as pd
from engine.experiments.wheel_synth_crash import S, iv, r, norm, sim, st, cagr


def put(s, k, v, rr, t):
    if t <= 0:
        return max(k - s, 0.0)
    d1 = (np.log(s / k) + (rr + v * v / 2) * t) / (v * np.sqrt(t)); d2 = d1 - v * np.sqrt(t)
    return k * np.exp(-rr * t) * norm.cdf(-d2) - s * norm.cdf(-d1)


def hedged(m, h, otm, ratio, start, end=None):
    e = sim(m, True, start, end)
    s, v, rr = S[e.index], iv[e.index] * h, r[e.index]
    ret, k, i0, prev = e.pct_change().fillna(0), None, 0, 0.0
    for i in range(len(s)):
        if k is not None:
            p = put(s.iloc[i], k, v.iloc[i], rr.iloc[i], (90 - (s.index[i] - s.index[i0]).days) / 365)
            ret.iloc[i] += ratio * (p - prev) / s.iloc[i0]; prev = p
        if i % 21 == 0:
            k, i0 = s.iloc[i] * (1 - otm), i
            prev = put(s.iloc[i], k, v.iloc[i], rr.iloc[i], 90 / 365)
    return (1 + ret).cumprod()


M = 1.422                                                          # wheel_synth_crash.py calibration, calls on down days
target = cagr(sim(M, True, '2020-03-02')) - (0.3131 - 0.2981)
lo, hi = 0.5, 3.0
for _ in range(20):
    h = (lo + hi) / 2; lo, hi = (h, hi) if cagr(hedged(M, h, 0.10, 0.5, '2020-03-02')) > target else (lo, h)
print(f"hedge vol factor h = {h:.3f} (cagr / sharpe / max dd)")
for mm in (M, 1.0):
    for lab, a, b in (('1999-03..2026', '1999-03-10', None), ('dot-com 2000-03..2002-12', '2000-03-01', '2002-12-31'),
                      ('GFC 2007-10..2009-06', '2007-10-01', '2009-06-30'), ('2020-03..2026', '2020-03-02', None)):
        print(f"  m {mm} {lab:26s} none {st(sim(mm, True, a, b))}", end='')
        for otm, ratio in ((0.10, 0.5), (0.10, 1.0), (0.20, 1.0)):
            print(f" | {otm:.0%} x{ratio} {st(hedged(mm, h, otm, ratio, a, b))}", end='')
        print()
