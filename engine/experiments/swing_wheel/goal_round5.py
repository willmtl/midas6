"""Goal round 5: the gates of rounds 1-4 refit with the objective turned around. Rounds 1-4 maximised IS CAGR with IS Sharpe >= 3.1,
so every candidate spent its Sharpe gain on CAGR and landed at IS Sharpe 3.10. Here: max IS Sharpe with IS CAGR >= the main's 77.4%,
weight bound 2, no margin. Candidates: stack vol target (20d, 20 / 30%, with the 5d guard), overlays x0.5 / x0.75 while QQQ < 150d / 200d,
and both together. Goal rule as round 3 (full and OOS CAGR and Sharpe, ex best 10 days >= main) and strict rule; bootstrap for passes.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round5.py > engine/reports/goal_round5.txt"""
src = open('engine/experiments/swing_wheel/goal_regime.py').read()
exec(src[:src.index('print(f"regimes on')])
c0 = cg(e0[IS], bv[IS])
objp = lambda e: sha(e) if cg(e, bv[IS]) >= c0 else -1e9 + cg(e, bv[IS])   # fitw reads objp from globals; used on IS days only
Gs = pd.Series(Gfull, ix); rv = (Gs.rolling(20).std() * 252 ** .5).shift(1).bfill().to_numpy()
tr = lambda L: (qc < qc.rolling(L).mean()).shift(1).reindex(ix).fillna(False).to_numpy().astype(bool)
C = {'main weights refit': (Gv, None)}
for t in (.2, .3): C[f'stack vol target {t:.0%} + guard'] = (Gfull * np.minimum(1, t / rv) * gv, None)
for L in (150, 200):
    for m in (.5, .75): C[f'overlays x{m} while QQQ < {L}d'] = (Gv, np.where(tr(L), m, 1.)[:, None])
C['vol target 20% + guard, overlays x0.5 < 150d'] = (Gfull * np.minimum(1, .2 / rv) * gv, np.where(tr(150), .5, 1.)[:, None])
print(f"main: {' '.join(f'{x:.3f}' for x in s0)}  (full CAGR, Sharpe, IS CAGR, Sharpe, OOS CAGR, Sharpe, ex best 10 Sharpe)")
print(f"{'candidate':45s}| full CAGR Sharpe DD | IS CAGR Sharpe | OOS CAGR Sharpe | ex10 | goal | strict | boot | weights")
for lbl, (G, mult) in C.items():
    w, f = fitw(G, mult, hi=2); e = evp(w, G, mult); s = st(e)
    goal = s[0] >= s0[0] and s[1] >= s0[1] and s[4] >= s0[4] and s[5] >= s0[5] and s[6] >= s0[6]
    strict = all(a >= b - 1e-9 for a, b in zip(s, s0))
    pb = np.mean([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI]) if goal else np.nan
    x = e + bv; dd = (np.cumprod(1 + x) / np.maximum.accumulate(np.cumprod(1 + x)) - 1).min()
    print(f"{lbl:45s}| {s[0]:6.1%} {s[1]:4.2f} {dd:6.1%} | {s[2]:6.1%} {s[3]:4.2f} | {s[4]:6.1%} {s[5]:4.2f} | {s[6]:4.2f} | "
          f"{'YES' if goal else 'no ':3s} | {'YES' if strict else 'no ':3s} | {pb:4.0%} | " + " ".join(f"{v:.2f}" for v in w))
