"""Goal round 3: robustness of round 2's closest candidate, overlays x0.5 while QQQ < 200d with weight bound 2 (goal_round2.md:
full 67.5 / 2.99, OOS 57.3 / 2.84 vs main 67.3 / 2.97, 55.3 / 2.80; IS CAGR 75.9 vs 77.4). Neighbours: multiplier 0.25 / 0.5 / 0.75
x trend 150 / 200 / 250 days, weights refit each (bound 2). Goal rule here = full and OOS CAGR and Sharpe >= main, ex best 10 days
Sharpe >= main; paired block bootstrap (500 paths, mean block 20 days) P(better full CAGR and Sharpe) for each; shares per-trade size
and peak overlay use reported.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round3.py > engine/reports/goal_round3.txt"""
src = open('engine/experiments/swing_wheel/goal_regime.py').read()
exec(src[:src.index('print(f"regimes on')])
print(f"main: {' '.join(f'{x:.3f}' for x in s0)}  (full CAGR, Sharpe, IS CAGR, Sharpe, OOS CAGR, Sharpe, ex best 10 Sharpe)")
print("trend  mult | full CAGR Sharpe DD | IS CAGR Sharpe | OOS CAGR Sharpe | ex10 | goal | boot | shares %/trade above/below | peak use | weights")
for L in (150, 200, 250):
    bl = (qc < qc.rolling(L).mean()).shift(1).reindex(ix).fillna(False).to_numpy().astype(bool)
    for m in (.25, .5, .75):
        mult = np.where(bl, m, 1.)[:, None]; w, f = fitw(Gv, mult, hi=2); e = evp(w, Gv, mult); s = st(e)
        ok = s[0] >= s0[0] and s[1] >= s0[1] and s[4] >= s0[4] and s[5] >= s0[5] and s[6] >= s0[6]
        pb = np.mean([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI])
        x = e + bv; dd = (np.cumprod(1 + x) / np.maximum.accumulate(np.cumprod(1 + x)) - 1).min()
        print(f"{L:4d} {m:5.2f} | {s[0]:6.1%} {s[1]:4.2f} {dd:6.1%} | {s[2]:6.1%} {s[3]:4.2f} | {s[4]:6.1%} {s[5]:4.2f} | {s[6]:4.2f} | "
              f"{'YES' if ok else 'no ':3s} | {pb:4.0%} | {5 * w[0]:.1f} / {5 * w[0] * m:.1f} | {(Av * w * mult).sum(1).max():4.2f} | " + " ".join(f"{v:.2f}" for v in w))
