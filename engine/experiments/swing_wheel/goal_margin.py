"""Margin versions of the main model (overlays x0.5 after VIX / VIX3M > 1.05, goal_round6). The main model never borrows: overlays
above 100% of equity are cut pro rata and the stack takes only the rest. Here gross exposure may reach L x equity, borrowed part pays
bills + 1.5%/yr (IBKR Pro tier): (a) overlays uncut up to L, stack still the rest; (b) the stack stays at 100% beside the overlays,
gross capped at L; weights refit (bound 2), same objective; (c) the main model scaled x L, no refit. Baseline = the main model.
Usage: python -W ignore engine/experiments/swing_wheel/goal_margin.py > engine/reports/goal_margin.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in')])
GM = np.where(ratio > 1.05, .5, 1.)[:, None]
SPREAD = .015 / 252
L, MODE = 1., 'a'


def evp(w, G, mult=None, cost=2e-4):
    Wt = w[None, :] * (1 if mult is None else mult)
    u = (Av * Wt).sum(1); kk = np.minimum(1, L / np.maximum(u, 1e-9))
    s = np.clip((1 if MODE == 'a' else L) - kk * u, 0, 1)
    return kk * (Ov * Wt).sum(1) + s * G - np.abs(np.diff(s, prepend=s[0])) * cost - np.maximum(kk * u + s - 1, 0) * SPREAD


w1, _ = fitw(Gv, GM); e0 = evp(w1, Gv, GM); s0 = st(e0)
Wt = w1[None, :] * GM; u = (Av * Wt).sum(1)
print(f"main model (no margin): overlays use > 100% of equity on {(u > 1).mean():.1%} of days, median use {np.median(u):.0%}")
show("main model, no margin", Gv, GM)
for MODE, nm in (('a', 'overlays uncut'), ('b', 'stack full beside overlays')):
    for L in (1.25, 1.5, 2.):
        w, f = fitw(Gv, GM, hi=2); e = evp(w, Gv, GM)
        g = (np.minimum(1, L / np.maximum((Av * w[None, :] * GM).sum(1), 1e-9)) * (Av * w[None, :] * GM).sum(1))
        g = g + np.clip((1 if MODE == 'a' else L) - g, 0, 1)
        F, fitw = fitw, lambda *a, **k: (w, f)                  # show() refits with bound 1: hand it this fit
        show(f"{nm}, gross <= {L}", Gv, GM)
        fitw = F
        print(f"   mean gross {g.mean():.2f}, p95 {np.quantile(g, .95):.2f}, days borrowing {(g > 1).mean():.0%}")
L, MODE = 1., 'a'
for k in (1.25, 1.5):
    e = k * e0 - (k - 1) * SPREAD; s = st(e); x = e + bv
    dd = (np.cumprod(1 + x) / np.maximum.accumulate(np.cumprod(1 + x)) - 1).min()
    print(f"{'main model x' + str(k) + ' (all scaled)':42s}| {s[0]:6.1%} {s[1]:4.2f} {dd:6.1%} | {s[2]:6.1%} {s[3]:4.2f} | {s[4]:6.1%} {s[5]:4.2f} | {s[6]:4.2f}")
