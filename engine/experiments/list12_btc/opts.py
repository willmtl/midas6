# Shared helpers for List 12 #91/#92/#95/#97: 15:50 chains for IBIT / ETHA (per-day cache written by data.chain_at),
# quotes, spread trades (buy at ask / sell at bid, intrinsic at expiry), Black-Scholes implied vol.
import glob, numpy as np, pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm
ROOT = '/workspace/C--workspace-rotation/engine/.cache/chain_1550'

STORE = '/workspace/C--workspace-rotation/.claude-deck/vwt/.rotation-cache/chain_1550'

def chains(tk, files=None):
    C = pd.concat([pd.read_parquet(f) for f in files or sorted(glob.glob(f'{ROOT}/{tk}/days/*.parquet'))])
    C = C[(C.bid > 0) & (C.ask > C.bid)].copy()
    C['right'] = C.right.astype(str).str.upper().str[0]
    C['date'] = pd.to_datetime(C.date); C['expiration'] = pd.to_datetime(C.expiration)
    return C.set_index(['date', 'right', 'expiration', 'strike']).sort_index()

def pick(C, d, right, S, dte, mny):
    """expiry nearest dte calendar days, strikes nearest S*m for m in mny; None if missing."""
    try: ch = C.loc[(d, right)]
    except KeyError: return None
    xs = ch.index.get_level_values(0).unique(); x = xs[np.argmin(np.abs((xs - d).days - dte))]
    ks = ch.loc[x].index.values
    return x, [ks[np.argmin(np.abs(ks - S * m))] for m in mny]

def quote(C, d, right, x, k):
    try: r = C.loc[(d, right, x, k)]; return float(r.bid), float(r.ask)
    except KeyError: return None

def spread_value(C, d, right, x, ks, sg, S, side):
    """value per 1 spread (x100). side 'buy' = pay ask on longs / bid on shorts, 'sell' = the reverse, 'mid'.
    On/after expiry: intrinsic at S. Missing quote before expiry: None (caller carries the last mark)."""
    if d >= x:
        return sum(s * max((S - k) if right == 'C' else (k - S), 0) for s, k in zip(sg, ks)) * 100
    q = [quote(C, d, right, x, k) for k in ks]
    if any(v is None for v in q): return None
    if side == 'mid': return sum(s * (b + a) / 2 for s, (b, a) in zip(sg, q)) * 100
    long_px = (lambda b, a: a) if side == 'buy' else (lambda b, a: b)
    short_px = (lambda b, a: b) if side == 'buy' else (lambda b, a: a)
    return sum(s * (long_px(b, a) if s > 0 else short_px(b, a)) for s, (b, a) in zip(sg, q)) * 100

def bs(S, K, T, v, right):
    d1 = (np.log(S / K) + v * v * T / 2) / (v * np.sqrt(T)); d2 = d1 - v * np.sqrt(T)
    return S * norm.cdf(d1) - K * norm.cdf(d2) if right == 'C' else K * norm.cdf(-d2) - S * norm.cdf(-d1)

def iv(px, S, K, T, right):
    try: return brentq(lambda v: bs(S, K, T, v, right) - px, 0.01, 5)
    except ValueError: return np.nan

def on_or_after(days, d):
    i = days.searchsorted(d); return days[i] if i < len(days) else None

def spread_leg(C, S, days, d0, d1, PREM=.10, RF=.045):
    """compound return of a sleeve holding PREM of capital in ~45 DTE 100/110 call spreads (rest in bills) from d0 to d1, rolling at 7 days left."""
    cap, d, rolls = 1.0, d0, 0
    while d < d1:
        p = pick(C, d, 'C', S[d], 45, (1.0, 1.1))
        if p is None: return np.nan, rolls
        x, ks = p
        if ks[0] >= ks[1]: return np.nan, rolls   # sparse strikes: no 10%-wide spread
        cost = spread_value(C, d, 'C', x, ks, (1, -1), S[d], 'buy')
        if not cost or cost <= 0: return np.nan, rolls
        out = min(d1, days[days.searchsorted(x - pd.Timedelta(days=7)) - 1] if x - pd.Timedelta(days=7) > d else x)
        out = on_or_after(days, out) or days[-1]
        v = spread_value(C, out, 'C', x, ks, (1, -1), S[out], 'sell')
        j = days.searchsorted(out)
        while v is None and j > days.searchsorted(d) + 1:   # missing quote: step back a session
            j -= 1; out = days[j]; v = spread_value(C, out, 'C', x, ks, (1, -1), S[out], 'sell')
        if v is None: return np.nan, rolls
        v = max(v, max(0, min(S[out] - ks[0], ks[1] - ks[0])) * 100)   # floor at intrinsic: exercise the long rather than sell a wide bid (illiquid ETHA)
        bills = (1 - PREM) * (1 + RF * (out - d).days / 365)
        cap *= bills + PREM * v / cost; rolls += 1
        if out <= d: break
        d = out
    return cap - 1, rolls
