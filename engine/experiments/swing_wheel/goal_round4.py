"""Goal round 4: volatility-targeted stack (continuous gate). Round 1 tested only an on/off guard level. Here the stack is
scaled by k = min(1, target / realized vol), realized vol = the unguarded stack's own std over L days to the prior close (x sqrt 252);
the scaled-out part sits in bills. Never above 1x (no leverage). Grid: L 10 / 20 / 60 x target 20..60%, with and without the main's
5d-vol guard on top; weights refit (bound 1), no margin. Goal rule as round 3 (full and OOS CAGR and Sharpe, ex best 10 days >= main)
+ IS rule as round 1; bootstrap for goal passes.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round4.py > engine/reports/goal_round4.txt"""
src = open('engine/experiments/swing_wheel/goal_regime.py').read()
exec(src[:src.index('print(f"regimes on')])
Gs = pd.Series(Gfull, ix)
print(f"main: {' '.join(f'{x:.3f}' for x in s0)}  (full CAGR, Sharpe, IS CAGR, Sharpe, OOS CAGR, Sharpe, ex best 10 Sharpe)")
print(f"unguarded stack realized vol 20d: median {Gs.rolling(20).std().median() * 252 ** .5:.0%}, p90 {Gs.rolling(20).std().quantile(.9) * 252 ** .5:.0%}")
print("L  target guard | full CAGR Sharpe DD | IS CAGR Sharpe | OOS CAGR Sharpe | ex10 | goal | strict | boot | mean stack k | weights")
for L in (10, 20, 60):
    rv = (Gs.rolling(L).std() * 252 ** .5).shift(1).bfill().to_numpy()
    for tgt in (.2, .3, .4, .5, .6):
        for gd in (False, True):
            k = np.minimum(1, tgt / rv) * (gv if gd else 1); G = Gfull * k
            w, f = fitw(G); e = evp(w, G); s = st(e)
            goal = s[0] >= s0[0] and s[1] >= s0[1] and s[4] >= s0[4] and s[5] >= s0[5] and s[6] >= s0[6]
            strict = all(a >= b - 1e-9 for a, b in zip(s, s0))
            pb = np.mean([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI]) if goal else np.nan
            x = e + bv; dd = (np.cumprod(1 + x) / np.maximum.accumulate(np.cumprod(1 + x)) - 1).min()
            print(f"{L:2d} {tgt:5.0%} {'yes' if gd else 'no ':3s} | {s[0]:6.1%} {s[1]:4.2f} {dd:6.1%} | {s[2]:6.1%} {s[3]:4.2f} | {s[4]:6.1%} {s[5]:4.2f} | "
                  f"{s[6]:4.2f} | {'YES' if goal else 'no ':3s} | {'YES' if strict else 'no ':3s} | {pb:4.0%} | {k.mean():.2f} | " + " ".join(f"{v:.2f}" for v in w))
