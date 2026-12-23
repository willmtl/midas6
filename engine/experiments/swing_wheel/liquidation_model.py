# Liquidation model of the live stack (wheel_live + overlays_live A/D/S legs) in an overnight QQQ gap (2026-12-23).
# Black-Scholes marks (no skew), three margin regimes, CAD base-currency funding, and the real gross of fx carry / ETF trend.
# shortcut: one representative position set per wheel phase, not the daily backtest book; skew ignored (understates the
# S long-put gain and the short-put loss alike); IBKR minimums per contract ignored. Upgrade: replay real IBKR positions.
import math, numpy as np, pandas as pd, yfinance as yf
N = lambda x: 0.5 * (1 + math.erf(x / 2 ** .5))
def bs(S, K, T, v, call):
    if T <= 0: return max(0.0, (S - K) if call else (K - S))
    d1 = (math.log(S / K) + .5 * v * v * T) / (v * T ** .5); d2 = d1 - v * T ** .5
    return S * N(d1) - K * N(d2) if call else K * N(-d2) - S * N(-d1)
def strike(S, T, v, delta, call):  # strike with the given |delta|
    d1 = -_inv(delta) if not call else _inv(delta)
    return S * math.exp(-d1 * v * T ** .5 + .5 * v * v * T)
_inv = lambda p: min(np.linspace(-5, 5, 20001), key=lambda x: abs(N(x) - p))
S0, V0, Y = 100.0, 0.21, 365.0                    # QQQ IV ~ VIX 17 x 1.25 (VIX 17.3 on 2026-12-22)
IV_AFTER = {-.10: .40, -.20: .60, -.30: .80, -.40: .95}   # assumed QQQ IV after the gap (2020-03 peak about 0.85)
# position: (qty per 1 NAV, call?, strike, days to expiry); qty < 0 = short
def legs(phase):
    L = []
    if phase == 'put':                                                    # wheel: 0.20-delta 7-DTE put on all cash
        k = strike(S0, 7 / Y, V0, .20, False); L.append(('wheel put', -1 / k, False, k, 7))
    else:                                                                 # assigned: shares + 0.50-delta 7-DTE call
        L.append(('shares', 1 / S0, None, 0, 0))
        if phase == 'shares+call':
            k = strike(S0, 7 / Y, V0, .50, True); L.append(('wheel call', -1 / S0, True, k, 7))
        else:                                                             # A: 0.10/0.02-delta 7-DTE bull put spread
            ks, kl = strike(S0, 7 / Y, V0, .10, False), strike(S0, 7 / Y, V0, .02, False)
            q = min(2 / S0, .15 / (ks - kl)); L += [('A short put', -q, False, ks, 7), ('A long put', q, False, kl, 7)]
    kp, kc = strike(S0, 7 / Y, V0, .15, False), strike(S0, 7 / Y, V0, .15, True)    # D: double calendar, debit 3%
    deb = sum(bs(S0, k, 30 / Y, V0, c) - bs(S0, k, 7 / Y, V0, c) for k, c in ((kp, False), (kc, True))); q = .03 / deb
    L += [('D short put', -q, False, kp, 7), ('D long put', q, False, kp, 30), ('D short call', -q, True, kc, 7), ('D long call', q, True, kc, 30)]
    L += [('S long put', 1 / S0, False, .98 * S0, 30), ('S short put', -1 / S0, False, .92 * S0, 30)]   # S: 2%/8% put spread
    return L
def val(L, S, v, dt=0):
    return sum(q * (S if c is None else bs(S, k, (d - dt) / Y, v, c)) for _, q, c, k, d in L)
def regt(L, S, v, dt, stock=.25, assigned=False):  # assigned: the put becomes shares bought with its cash (fully paid)  # Reg-T maintenance: naked short put, long stock; covered/defined-risk legs by IBKR rules
    r = 0.0; shares = sum(q for n, q, c, k, d in L if c is None)
    for n, q, c, k, d in L:
        if c is None: r += stock * q * S
        elif n == 'wheel put' and assigned: r += -q * stock * S
        elif n == 'wheel put': r += -q * (bs(S, k, (d - dt) / Y, v, c) + max(.2 * S - max(0, S - k), .1 * k))
        elif n == 'A short put': r += -q * (k - [kk for nn, _, _, kk, _ in L if nn == 'A long put'][0])
    return r                                    # calendars (long expires later), debit spread S, covered call: 0
def pm(L, S, v, dt, scan=.15, conc=.30):        # portfolio margin: worst P&L over the scan (vol up on down moves) + concentration
    now = val(L, S, v, dt)
    moves = [(m, v * (1.25 if m < 0 else .9)) for m in np.linspace(-scan, scan, 11)] + [(-conc, v * 1.5)]
    return max(0.0, -min(val(L, S * (1 + m), vv, dt) - now for m, vv in moves))
REG = {'Reg-T': lambda L, S, v, dt: regt(L, S, v, dt), 'Reg-T, put assigned (hold the stock)': lambda L, S, v, dt: regt(L, S, v, dt, assigned=True), 'PM': lambda L, S, v, dt: pm(L, S, v, dt),
       'crisis house (Reg-T stock 50%, PM scan 25% / conc. 40%)': lambda L, S, v, dt: max(regt(L, S, v, dt, .50), pm(L, S, v, dt, .25, .40))}
fx = yf.download('CAD=X', start='2015-01-01', progress=False, auto_adjust=True)['Close'].squeeze()
qq = yf.download('QQQ', start='2015-01-01', progress=False, auto_adjust=True)['Close'].squeeze()
d = pd.concat([qq.pct_change(), fx.pct_change()], axis=1, keys=['q', 'f']).dropna()
beta = d.f.cov(d.q) / d.q.var(); f5 = fx.pct_change(5).max(); fdn = d.f[d.q < -.04]
print(f"USD/CAD: beta to QQQ {beta:.3f}; mean on QQQ < -4% days {fdn.mean()*100:+.2f}% (n {len(fdn)}); worst 5d USD rise {f5*100:.1f}%")
print("\nphase | margin | gap | IV | equity after | req before | req after | cover after | CAD cash: equity / cover")
for ph in ('put', 'shares+call', 'shares+A'):
    L = legs(ph); v0 = val(L, S0, V0)
    for rn, fn in REG.items():
        rb = fn(L, S0, V0, 0)
        for g, v1 in IV_AFTER.items():
            pl = val(L, S0 * (1 + g), v1, 1) - v0; eq = 1 + pl; ra = fn(L, S0 * (1 + g), v1, 1)
            x = 1 + max(beta * g, 0) + f5 * (g <= -.30)       # USD/CAD up in the crash (beta, plus the worst 5d at <= -30%)
            # CAD cash funding: USD P&L and the USD requirement both scale by x; the CAD cash does not
            eqc = 1 + pl * x if ph == 'put' else 1 + pl * x       # shares bought with a USD loan against CAD cash: same form
            print(f"{ph:11s}|{rn[:12]:12s}|{g*100:4.0f}%|{v1:.2f}|{eq*100:5.1f}%|{rb*100:5.1f}%|{ra*100:5.1f}%|"
                  f"{eq / ra if ra else float('inf'):5.2f}x|{eqc*100:5.1f}% / {eqc / (ra * x) if ra else float('inf'):5.2f}x")
for ph in ('put', 'shares+call', 'shares+A'):    # gap that triggers liquidation
    L = legs(ph); v0 = val(L, S0, V0)
    for rn, fn in REG.items():
        hit = next((g for g in np.arange(-.01, -.71, -.01)
                    if 1 + val(L, S0 * (1 + g), .21 + (.95 - .21) * min(1, -g / .4), 1) - v0 < fn(L, S0 * (1 + g), .21 + (.95 - .21) * min(1, -g / .4), 1)), None)
        print(f"  liquidation gap {ph:11s} {rn[:12]:12s}: " + (f"{hit*100:.0f}%" if hit is not None else "none down to -70%"))
# real gross of the overlay streams the shortcut table set to 1
src = open('engine/experiments/swing_wheel/etf_trend.py').read(); exec(src[:src.index('for L in (252')])
for L_ in (252, 126, 63):
    sig = np.sign(A.add(1).rolling(L_).apply(np.prod, raw=True) - 1); w = (sig * .10 / vol / A.shape[1] * 3)['2020':]
    lo, sh_ = w.clip(lower=0).sum(1), (-w.clip(upper=0)).sum(1)
    print(f"etf trend {L_}: gross mean {(lo + sh_).mean():.2f} max {(lo + sh_).max():.2f}; long max {lo.max():.2f}, short max {sh_.max():.2f}")
print("fx carry: 0.5 long + 0.5 short by construction (W = +-1/2 on top/bottom 2), gross <= 1.00")
