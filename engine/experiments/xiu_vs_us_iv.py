"""XIU (m-x.ca, see xiu_wheel_synth.py) vs US option prices today: ATM IV, 0.20-delta put IV, IV / 30-day realized vol and
bid/ask spread as % of mid, same ~29-day expiry (2027-01-15), from live Yahoo chains for EWC (MSCI Canada), SPY, QQQ.
IV from mid quotes, Black-Scholes on the parity-implied forward (European approximation).
  deck-stack exec backend -- python -m engine.experiments.xiu_vs_us_iv"""
import math
import numpy as np
import yfinance as yf
from statistics import NormalDist

N, r = NormalDist(), 0.037


def bs(F, k, v, T, put):
    d1 = (math.log(F / k) + v * v * T / 2) / (v * math.sqrt(T)); d2 = d1 - v * math.sqrt(T)
    c = math.exp(-r * T) * (F * N.cdf(d1) - k * N.cdf(d2))
    return c - math.exp(-r * T) * (F - k) if put else c


def iv(p, F, k, T, put):
    lo, hi = 0.01, 3.0
    if not p > bs(F, k, lo, T, put):
        return np.nan
    for _ in range(60):
        m = (lo + hi) / 2; lo, hi = (m, hi) if bs(F, k, m, T, put) < p else (lo, m)
    return m


for t in ('EWC', 'SPY', 'QQQ'):
    tk = yf.Ticker(t)
    px = tk.history(period='3mo')['Close']
    S, rv = px.iloc[-1], np.log(px).diff().tail(30).std() * math.sqrt(252)
    exp = min(tk.options, key=lambda e: abs(np.datetime64(e) - np.datetime64('2027-01-15')))
    ch = tk.option_chain(exp)
    T = (np.datetime64(exp) - np.datetime64('2026-12-17')).astype(int) / 365
    c, p = ch.calls.set_index('strike'), ch.puts.set_index('strike')
    both = c.index.intersection(p.index)
    k0 = both[np.argmin(abs(both - S))]
    mid = lambda d, k: (d.bid[k] + d.ask[k]) / 2
    F = k0 + (mid(c, k0) - mid(p, k0)) * math.exp(r * T)
    atm = np.mean([iv(mid(c, k0), F, k0, T, False), iv(mid(p, k0), F, k0, T, True)])
    best = None
    for k in p.index[p.index < S]:
        if p.bid[k] <= 0:
            continue
        v = iv(mid(p, k), F, k, T, True)
        if np.isnan(v):
            continue
        dl = N.cdf((math.log(F / k) + v * v * T / 2) / (v * math.sqrt(T))) - 1
        if best is None or abs(abs(dl) - 0.20) < abs(abs(best[2]) - 0.20):
            best = (k, v, dl, p.bid[k], p.ask[k])
    k, v, dl, b, a = best
    print(f"{t} {exp} S {S:.2f} RV30 {rv:.3f} ATM iv {atm:.3f} (iv/rv {atm / rv:.2f}) | 0.20d put K {k} iv {v:.3f} "
          f"delta {dl:.2f} bid/ask {b}/{a} spread {(a - b) / ((a + b) / 2):.0%} of mid, bid/S {b / S:.2%}")
