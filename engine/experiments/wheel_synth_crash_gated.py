"""Crash test of the candidate on the synthetic 1999-2026 QQQ wheel (wheel_synth_crash): calls on down days only, and
while shares are held with no call open, k extra 5-session structures per 100 shares of equity (0.20 put, bull put 0.20/0.05, risk reversal 0.20/0.20;
settled at intrinsic at expiry, never assigned; each leg at VXN x m x its 2020+ median smile ratio to the ATM IV, smile_ratios.py). No option data before 2020 so the ATM put > call IV gate is replaced by random days
at its 53% rate (median of 5 seeds by max DD) or every day. Max Reg T maintenance (25% shares + short put requirement) / equity."""
import json
import numpy as np
import pandas as pd
from engine.experiments.wheel_synth_crash import S, iv, r, T, bs, st, cagr, norm


SMILE = json.load(open('engine/live/state/smile.json'))   # IV(right, delta) / ATM IV, smile_ratios.py
print('smile ratios missing (flat vol used):', [k for k in (f'{r}{d:.2f}_{x}' for r, d in (('P', .05), ('P', .1), ('P', .15), ('P', .2), ('P', .3), ('P', .4), ('C', .2), ('C', .3), ('C', .5)) for x in (3, 7, 14, 21, 30)) if k not in SMILE])
pay = lambda k, rt, p: max(p - k, 0) if rt == 'C' else max(k - p, 0)
strike = lambda p, sv, ri, rt, de, T=T: p * np.exp(-norm.inv_cdf(de if rt == 'C' else 1 - de) * sv * np.sqrt(T) + (ri + sv * sv / 2) * T)


def bsT(s, k, v, rr, right, T):
    d1 = (np.log(s / k) + (rr + v * v / 2) * T) / (v * np.sqrt(T)); d2 = d1 - v * np.sqrt(T)
    return k * np.exp(-rr * T) * norm.cdf(-d2) - s * norm.cdf(-d1) if right == 'P' else s * norm.cdf(d1) - k * np.exp(-rr * T) * norm.cdf(d2)


def margin(xl, p):
    """Reg T: short put + long put = spread width; naked short put = intrinsic + max(20% spot - OTM, 10% strike)."""
    sp = [(k, q) for k, rt, q in xl if rt == 'P' and q < 0]
    lp = [k for k, rt, q in xl if rt == 'P' and q > 0]
    return sum(-q * ((k - lp[0]) if lp else pay(k, 'P', p) + max(0.2 * p - max(p - k, 0), 0.1 * k)) for k, q in sp)


def sim2(m, start, end=None, k2=0.0, gate=None, legs=(('P', 0.20, -1),), dte=7):
    s, v, rr = S[start:end], iv[start:end] * m, r[start:end]
    cash, sh, opt, xp, eq, req = 1.0, 0.0, None, None, [], []
    for i, d in enumerate(s.index):
        p, sv, ri = s.iloc[i], v.iloc[i], rr.iloc[i]
        cash *= 1 + (ri + (0.015 if cash < 0 else 0)) / 252
        if opt and i >= opt[2]:
            k, right, _, n = opt
            if right == 'P' and p < k: cash -= k * n; sh = n
            if right == 'C' and p > k: cash += k * sh; sh = 0
            opt = None
        if xp and i >= xp[1]:
            cash += sum(n * pay(kk, rt, p) for kk, rt, n in xp[0]); xp = None
        kp = p * np.exp(-norm.inv_cdf(0.80) * sv * np.sqrt(T) + (ri + sv * sv / 2) * T)
        if opt is None and i + 5 < len(s):
            if sh == 0:
                n = cash / kp; cash += bs(p, kp, sv, ri, 'P') * n; opt = (kp, 'P', i + 5, n)
            elif p < s.iloc[i - 1]:
                k = p * np.exp((ri + sv * sv / 2) * T); cash += bs(p, k, sv, ri, 'C') * sh; opt = (k, 'C', i + 5, sh)
        if k2 and sh > 0 and opt is None and xp is None and i + round(dte * 5 / 7) < len(s) and (gate is None or gate[i]):
            n = k2 * (cash + sh * p) / p
            vl = [sv * SMILE.get(f"{rt}{de:.2f}_{dte}", 1.0) for rt, de, _ in legs]       # each strike at its own smile vol
            xl = [(strike(p, w, ri, rt, de, dte / 365), rt, q * n) for (rt, de, q), w in zip(legs, vl)]
            cash -= sum(q * bsT(p, kk, w, ri, rt, dte / 365) for (kk, rt, q), w in zip(xl, vl)); xp = (xl, i + round(dte * 5 / 7), vl)
        e = cash + sh * p - (max(opt[0] - p, 0) * opt[3] if opt and opt[1] == 'P' else max(p - opt[0], 0) * sh if opt else 0) \
            + (sum(q * bsT(p, kk, w, ri, rt, (xp[1] - i) * 7 / 5 / 365) for (kk, rt, q), w in zip(xp[0], xp[2])) if xp else 0)   # marked with time value
        eq.append(e)
        req.append((0.25 * sh * p + (margin(xp[0], p) if xp else 0)) / e)
    return pd.Series(eq, s.index), pd.Series(req, s.index)


PUT, BULL, RR = (('P', 0.20, -1),), (('P', 0.20, -1), ('P', 0.05, 1)), (('P', 0.20, -1), ('C', 0.20, 1))
lo, hi = 0.3, 2.0
for _ in range(25):
    m = (lo + hi) / 2; lo, hi = (m, hi) if cagr(sim2(m, '2020-03-02')[0]) < .3131 else (lo, m)
print(f"calibrated m = {m:.3f} (calls on down days); cagr / sharpe / max dd | max maintenance / equity")
for lab, a, b in (('1999-03..2026', '1999-03-10', None), ('dot-com 2000-03..2002-10', '2000-03-10', '2002-10-09'),
                  ('2008 2007-10..2009-03', '2007-10-31', '2009-03-09'), ('2020-03..2026', '2020-03-02', None)):
    print(lab)
    for name, k2, rand, legs, dte in ([x + (7,) for x in (('wheel only', 0, False, PUT), ('put x1 every day', 1, False, PUT), ('put x2 every day', 2, False, PUT),
                                 ('put x2 random 53%', 2, True, PUT), ('bull put x2 every day', 2, False, BULL),
                                 ('bull put x2 random 53%', 2, True, BULL), ('risk rev x2 every day', 2, False, RR),
                                 *[(f'bull put {x:.2f}/{y:.2f} x2 every day', 2, False, (('P', x, -1), ('P', y, 1))) for x, y in ((0.30, 0.10), (0.40, 0.10), (0.15, 0.05))],
                                 *[(f'put {x:.2f} x2 every day', 2, False, (('P', x, -1),)) for x in (0.10, 0.30)],
                                 *[(f'risk rev {x:.2f}/{y:.2f} x2 every day', 2, False, (('P', x, -1), ('C', y, 1))) for x, y in ((0.10, 0.30), (0.30, 0.30), (0.20, 0.50))])] +
                                [(f'{nm} {d}d x2 every day', 2, False, lg, d) for d in (3, 14, 21, 30) for nm, lg in (('put', PUT), ('bull put', BULL), ('risk rev', RR))]):
        n = len(S[a:b])
        runs = [sim2(m, a, b, k2, np.random.default_rng(sd).random(n) < 0.53 if rand else None, legs, dte) for sd in range(5 if rand else 1)]
        e = sorted(runs, key=lambda x: (x[0] / x[0].cummax() - 1).min())[len(runs) // 2][0]   # median seed by max DD
        print(f"  {name:14s} {st(e)} | maint max {max(x[1].max() for x in runs):.2f}", flush=True)
