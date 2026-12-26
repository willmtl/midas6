"""RSI(2) dip-buy inside the adopted main strategy, on real excess over 3-month bills (rates_effect.md found the mix scripts' bills
earned ~0%; fixed in combo_longonly3.py 2026-12-26). Main = goal_round6 'overlays x0.5 while VIX/VIX3M > 1.05', weights
.86 .24 0 .04 0 0 .20 .20 .44 (rsi2 = 0). Question: keep the live RSI(2) carve-out (rsi2_live.py) or route its capital to the stack.
Rows: rsi2 weight 0 .. 0.20, two fundings: fixed slice (idle slice sits in bills, as mix_sweep) and carve-out (slice taken from the
stack only on days RSI(2) holds something, an upper bound since the position is known only at the close). Weights fixed, no refit.
Also RSI(2) alone: excess Sharpe by year and without its best days.
Usage: python -W ignore -m engine.experiments.swing_wheel.rsi2_main_check > engine/reports/rsi2_main_check.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in (.95')])
W1 = np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44]); k = list(O.columns).index('rsi2')
mult = np.where(ratio > 1.05, .5, 1.)[:, None]
r2 = O['rsi2'].to_numpy(); on = (r2 != 0).astype(float)
print(f"RSI(2) active {on.mean():.0%} of days (IS {on[IS].mean():.0%}, OOS {on[~IS].mean():.0%})")
for nm, m in (('full', slice(None)), ('IS', IS), ('OOS', ~IS)):
    x = r2[m]; print(f"  RSI(2) alone {nm:4s}: excess Sharpe {sha(x):5.2f}, ex best 10 {sha(np.sort(x)[:-10]):5.2f}, sum {x.sum():+.1%}")
print("  by year: " + ", ".join(f"{y} {sha(r2[ix.year == y]):.2f}" for y in sorted(set(ix.year))))
base = evp(W1, Gv, mult); sb = st(base)
print(f"\nmain (rsi2 0): " + " ".join(f"{v:.3f}" for v in sb) + "  (full CAGR, Sharpe, IS CAGR, Sharpe, OOS CAGR, Sharpe, ex best 10)")
Afix = Av.copy(); Acar = Av.copy(); Acar[:, k] = on
for lbl, AA in (('fixed slice', Afix), ('carve-out', Acar)):
    for x in (.04, .067, .10, .20):
        Av = AA; w = W1.copy(); w[k] = x; e = evp(w, Gv, mult); s = st(e)
        pb = np.mean([(cg(e[i], bv[i]) > cg(base[i], bv[i])) & (sha(e[i]) > sha(base[i])) for i in BI])
        print(f"  rsi2 {x:.3f} {lbl:11s}: " + " ".join(f"{v:.3f}" for v in s) + " | d OOS CAGR " f"{s[4] - sb[4]:+.2%} Sharpe {s[5] - sb[5]:+.3f} ex10 {s[6] - sb[6]:+.3f} | boot P(better both) {pb:.0%}")
Av = Afix
