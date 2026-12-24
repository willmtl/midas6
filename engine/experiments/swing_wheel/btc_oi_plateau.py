# BTC OI reset-then-stable, with the reset target = a past OI plateau instead of OI L=30/90 days ago (the user's idea,
# 2026-12-23). Plateau = a P-day window where OI stayed inside a 5% range, ending on or before the 30-day OI max and
# within LB days; its level = window median. Reset = OI >= X% under its 30d max and at or below (1+tol) x plateau
# level: mode 'last' = the latest plateau under (1-X) x max (the base the run-up started from); mode 'any' = any
# plateau with OI within +-tol of its level. Then OI stays inside 5% for S days (within 30 days) -> buy at close, hold H.
# Reuses btc_liq_oi.py (data, stats, the L30/L90 rule, overlay on the base). IS 2020-23 / OOS 2024+.
import contextlib, io, itertools
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('engine/experiments/swing_wheel/btc_liq_oi.py').read())
bIS, bOOS = IS, OOS   # session IS/OOS for show(); the exec'd base reuses these names
IS, OOS = D.index < '2024-01-01', D.index >= '2024-01-01'
def st(r):   # btc_liq_oi.py st(), clobbered by the exec'd base
    e = (1 + r).cumprod(); y = len(r) / 365
    sh = r.mean() / r.std() * 365 ** .5 if r.std() else 0
    return f"{(e.iloc[-1] ** (1 / y) - 1) * 100:6.1f}/{sh:5.2f}/{(e / e.cummax() - 1).min() * 100:6.1f}"
oi = D.oi.values; mx = D.oi.rolling(30).max().values
pk = D.oi.rolling(30).apply(np.argmax, raw=True).values           # offset of the 30d max inside the window
def plateaus(P):
    r = D.oi.rolling(P); return ((r.max() / r.min() - 1) <= .05).values, r.median().values
PL = {P: plateaus(P) for P in (7, 14)}
def plateau_rule(X, P, LB, tol, S, H, mode):
    stab, lvl = PL[P]; pos = np.zeros(len(D)); armed = -1; ent = []
    for t in range(LB, len(D)):
        peak = t - 29 + int(pk[t])
        j = np.flatnonzero(stab[t - LB:peak + 1]) + t - LB            # plateaus that ended by the peak
        if oi[t] <= (1 - X) * mx[t] and len(j):
            L = lvl[j]
            if mode == 'last':
                below = j[L <= (1 - X) * mx[t]]
                hit = len(below) and oi[t] <= (1 + tol) * lvl[below[-1]]
            else:
                hit = (np.abs(oi[t] / L - 1) <= tol).any()
            if hit: armed = t
        w = oi[t - S + 1:t + 1]
        if armed >= 0 and t - armed <= 30 and w.max() / w.min() - 1 <= .05 and pos[t] == 0 and t + 1 < len(D):
            pos[t + 1:t + 1 + H] = 1; ent.append(t); armed = -1
    return ret * pos, pos, ent
def tails(r, ent, H):
    # per-trade returns; share of total log gain from the best 3 trades; Sharpe without the best 5% of days
    tr = np.array([np.prod(1 + r.values[t + 1:t + 1 + H]) - 1 for t in ent])
    lg = np.log1p(tr); top3 = np.sort(lg)[-3:].sum() / lg.sum() if lg.sum() > 0 else np.nan
    x = r[r != 0]; cut = x[x < x.quantile(.95)]
    return f"trades {len(tr):3d} med {np.median(tr)*100:5.1f}% win {np.mean(tr > 0)*100:3.0f}% top3 {top3*100:4.0f}% of gain | S w/o best 5% days {cut.mean() / x.std() * np.sqrt(365):5.2f}"
print("reference: BTC 20d trend and the L30/L90 rule (btc_liq_oi.py)")
row('BTC 20d trend', ret * tr, tr, 0)
for X, L, S, H in itertools.product((.10,), (30, 90), (7,), (20, 40)):
    r, p, n = reset(X, L, S, H); row(f"reset X{X:.0%} L{L} S{S} H{H}", r, p, n)
print("\nPlateau target: rule | trades | per-trade tails")
res = {}
for mode, X, P, LB, tol, S, H in itertools.product(('last', 'any'), (.10, .20), (7, 14), (180, 365), (.03, .05), (3, 7), (20, 40)):
    r, p, ent = plateau_rule(X, P, LB, tol, S, H, mode); res[mode, X, P, LB, tol, S, H] = r
    nm = f"{mode} X{X:.0%} P{P} LB{LB} tol{tol:.0%} S{S} H{H}"
    row(nm, r, p, len(ent)); print(f"{'':34s}  {tails(r, ent, H)}  OOS trades {sum(D.index[t] >= pd.Timestamp('2024-01-01') for t in ent)}")
# OOS Sharpe spread by mode/S, to see what generalises across the grid (not the best cell)
def shr(r): r = r[OOS]; return r.mean() / r.std() * np.sqrt(365)
g = pd.Series({k: shr(v) for k, v in res.items()})
g.index = pd.MultiIndex.from_tuples(g.index, names=['mode', 'X', 'P', 'LB', 'tol', 'S', 'H'])
print("\nOOS Sharpe across the grid (median / min / max / share > 0.61 trend):")
for k in ('mode', 'S', 'X', 'P', 'LB', 'tol', 'H'):
    print(g.groupby(level=k).agg(['median', 'min', 'max', lambda s: (s > .61).mean()]).round(2).to_string(), '\n')
IS, OOS = bIS, bOOS
print("Overlay on the base (excess, 1.5%/yr margin spread on the weight)")
show('base (no margin)', Z['base'])
show('base + btc 20d trend 0.05', Z['base'] + .05 * Z['btc 20d trend'] - SP * .05)
o0 = ovl(reset(.10, 30, 7, 20)[0])
show('base + trend 0.05 + L30 reset 0.05', Z['base'] + .05 * Z['btc 20d trend'] + .05 * o0 - SP * .10)
# fixed middle-of-grid cells (chosen before looking: X10 P7 LB365 tol5 S7 H20/H40, both modes)
for mode, H in itertools.product(('last', 'any'), (20, 40)):
    o = ovl(res[mode, .10, 7, 365, .05, 7, H])
    show(f"base + {mode} H{H} 0.05", Z['base'] + .05 * o - SP * .05)
    show(f"base + trend 0.05 + {mode} H{H} 0.05", Z['base'] + .05 * Z['btc 20d trend'] + .05 * o - SP * .10)
    print(f"  corr vs trend {o.corr(Z['btc 20d trend']):.2f}, vs L30 reset {o.corr(o0):.2f}")
