"""Robustness of the oil_gate passes (overlays cut while WTI 63d > +25%; also WTI 20d < -15% x0, OVX > 1.5x 1y median x0.5).
1. threshold x lookback band, weights refit;  2. fixed main weights (no refit), so the gate alone is judged;
3. placebo: 300 random gates of 63-session blocks with the same share of days on, fixed main weights;
4. by year and the 10 biggest days given up / avoided.
Usage: python -u -W ignore engine/experiments/oil/oil_gate2.py > engine/reports/oil_gate2.txt"""
src = open('engine/experiments/oil/oil_gate.py').read()
exec(src[:src.index('print("\\n== 1.')])
wl = lambda n: lag(wti / wti.shift(n) - 1)
fx = lambda c, m: st(evp(W6, Gv, M6 * np.where(c, m, 1.)[:, None]))
fmt = lambda s: ' '.join(f'{x:.3f}' for x in s)
print(f"\nmain fixed: {fmt(s0)}")

print("\n== 1. band, weights refit (overlays x0 / x0.5 while WTI n-day change > th)")
for n in (42, 63, 126):
    for th in (.15, .2, .25, .3, .4):
        c = wl(n) > th
        for m in (0, .5):
            show(f"ovl x{m} WTI {n}d > +{th:.0%} ({np.mean(c):.0%})"[:42], Gv, M6 * np.where(c, m, 1.)[:, None])

print("\n== 2. fixed main weights (no refit): full CAGR Sharpe IS CAGR Sharpe OOS CAGR Sharpe ex10")
G2 = {f'WTI 63d > +{t:.0%}': wl(63) > t for t in (.15, .2, .25, .3, .4)}
G2.update({'WTI 20d < -15%': w20 < -.15, 'OVX > 1.5x 1y median': ovr > 1.5, 'WTI 63d < -25%': w63 < -.25})
for k, c in G2.items():
    for m in (0, .5):
        print(f"  {k:24s} x{m}: {fmt(fx(c, m))}")

print("\n== 3. placebo: random 63-session block gates, same days on as WTI 63d > +25%, overlays x0, fixed weights")
c = w63 > .25; p = np.mean(c); rng2 = np.random.default_rng(1); real = fx(c, 0)
PS = []
for _ in range(300):
    blk = rng2.random(len(ix) // 63 + 1) < p
    PS.append(fx(np.repeat(blk, 63)[:len(ix)], 0))
PS = np.array(PS)
for i, nm in enumerate(['full CAGR', 'full Sharpe', 'IS CAGR', 'IS Sharpe', 'OOS CAGR', 'OOS Sharpe', 'ex10']):
    print(f"  {nm:12s} real {real[i]:.3f}  placebo median {np.median(PS[:, i]):.3f} q90 {np.quantile(PS[:, i], .9):.3f}  share placebo >= real {np.mean(PS[:, i] >= real[i]):.0%}")

print("\n== 4. by year, main vs overlays x0 while WTI 63d > +25% (fixed weights)")
eg = evp(W6, Gv, M6 * np.where(c, 0, 1.)[:, None])
for y in sorted(set(ix.year)):
    m = ix.year == y
    print(f"  {y}: main {cg(e0[m], bv[m]):+.1%} gated {cg(eg[m], bv[m]):+.1%}  days on {c[m].sum()}  overlay P&L on gated days {(e0 - eg)[m & c].sum():+.1%}")
d = e0 - eg
print(f"  main - gated: 10 biggest gains given up {np.sort(d)[-10:].sum():+.1%}, 10 biggest losses avoided {-np.sort(d)[:10].sum():+.1%}, total {d.sum():+.1%}")
print(f"  today: WTI 63d {w63[-1]:+.1%} (gate {'ON' if w63[-1] > .25 else 'off'})")
