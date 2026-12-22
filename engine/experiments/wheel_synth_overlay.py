"""Crash test of wheel_struct_overlay.py: the same put structures overlaid on the synthetic Black-Scholes wheel back to
1999 (wheel_synth_crash.py, calls on down days), so the dot-com and 2008 crashes are in the sample. k structures per
100 wheel shares, back to back, held to expiry, marked to market daily with BS. IV = VXN x m on every strike: m 1.422
(the wheel's calibration, rich premium) and 1.0 (fair). Edge = CAGR minus the wheel levered to the same max DD.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_synth_overlay.py"""
import numpy as np
import pandas as pd
from engine.experiments.wheel_synth_crash import S, iv, r, norm, sim, st, cagr

STRUCT = {'short put 0.20 45d': (31, [(.20, -1)]), 'ratio 1x0.45/2x0.25 45d': (31, [(.45, 1), (.25, -2)]),
          'ratio 1x0.30/2x0.15 30d': (21, [(.30, 1), (.15, -2)]), 'ratio 1x0.30/2x0.15 7d': (5, [(.30, 1), (.15, -2)])}
START = '1999-03-10'
PERIODS = (('dot-com', '2000-03-10', '2002-10-09'), ('GFC', '2007-10-31', '2009-03-09'), ('2020-03+', '2020-03-02', None))


def put(s, k, v, rr, t):   # shortcut: flat vol across strikes (no skew), so OTM puts are underpriced at m 1.0
    if t <= 0:
        return max(k - s, 0.0)
    d1 = (np.log(s / k) + (rr + v * v / 2) * t) / (v * np.sqrt(t)); d2 = d1 - v * np.sqrt(t)
    return k * np.exp(-rr * t) * norm.cdf(-d2) - s * norm.cdf(-d1)


def overlay(e, m, n, legs, k):
    """Wheel equity e with k structures per 100 wheel shares, rebuilt at each expiry, BS mark to market daily."""
    s, v, rr = S[e.index], iv[e.index] * m, r[e.index]
    out, F, i = [], 1.0, 0
    while i < len(s):
        d, p0, j = s.index[i], s.iloc[i], min(i + n, len(s) - 1)
        if j == i:
            out.append(e.iloc[i] * F); break
        T = n * 7 / 5 / 365
        ks = [p0 * np.exp(-norm.inv_cdf(1 - dl) * v.iloc[i] * np.sqrt(T) + (rr.iloc[i] + v.iloc[i] ** 2 / 2) * T) for dl, _ in legs]
        val = lambda x, sv, ri, t: sum(q * put(x, kk, sv, ri, t) for (_, q), kk in zip(legs, ks))
        prem, qty = -val(p0, v.iloc[i], rr.iloc[i], T), k * e.iloc[i] / p0
        for h in range(i + 1, j + 1):
            pnl = val(s.iloc[h], v.iloc[h], rr.iloc[h], T * (j - h) / n) + prem
            out.append(max(e.iloc[h] * F + F * qty * pnl, 0.0))   # 0 = wiped out
        F = out[-1] / e.iloc[j] if out[-1] > 0 else 0.0; i = j
    return pd.Series([e.iloc[0]] + out[:len(e) - 1], e.index)


dd = lambda x: (x / x.cummax() - 1).min()
for m in (1.422, 1.0):
    e = sim(m, True, START)
    grid = {L: sim(m, True, START, lev=L) for L in np.round(np.arange(1.0, 3.01, 0.25), 2)}
    dds, cg = np.array([-dd(g) for g in grid.values()]), np.array([cagr(g) for g in grid.values()])
    o = np.argsort(dds); dds, cg = dds[o], cg[o]   # np.interp needs ascending x
    print(f"m {m}: wheel 1999-2026 {st(e)} | " + ' | '.join(f"{lb} dd {dd(e[a:b]) * 100:.1f}" for lb, a, b in PERIODS))
    print("  cagr / sharpe / max dd 1999-2026 | max dd dot-com, GFC, 2020-03+ | edge vs levered wheel at same DD")
    for name, (n, legs) in STRUCT.items():
        for k in (1, 2):
            g = overlay(e, m, n, legs, k)
            L = np.interp(-dd(g), dds, cg)
            print(f"  {name:24s} k{k} {st(g)} | " + ' | '.join(f"{dd(g[a:b]) * 100:6.1f}" for _, a, b in PERIODS)
                  + f" | {(cagr(g) - L) * 100:+.2f}{' (beyond lev 3 grid)' if -dd(g) > dds.max() else ''}", flush=True)
