"""Goal round 11 (user 2026-12-26: Sharpe 3+ without leverage or margin, without lowering return; "keep searching new streams").
Real bills. Baseline main + VIX gate 69.8% / 2.85. The stack owns most drawdowns (ideas100c_58) and is weak below VIX 15
(stack_gate.md). Two stack-level ideas, prior-close signals, no margin (the stack's capital is moved, never added):
  a. low-VIX swap: on days after VIX < th, a fraction f of the stack's capital sits in QQQ shares instead (QQQ adj close; 2 bp
     per unit switched).
  b. stack cut after VIX / VIX3M > th (stack x k, freed capital in bills), the overlays' gate applied to the stack too.
Refits: "keep return" (max IS Sharpe s.t. IS growth >= main) and main objective. Pass = full CAGR >= main AND Sharpe >= 3.0.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round11.py > engine/reports/goal_round11.txt"""
src = open('engine/experiments/swing_wheel/goal_rotation_shares.py').read()
exec(src[:src.index('run("all trades, cap')])

W = np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44])
e0 = evp(W, Gv, vixm); s0 = st(e0); g0 = ocg(e0[IS])
dd = lambda x: (np.cumprod(1 + x + bv) / np.maximum.accumulate(np.cumprod(1 + x + bv)) - 1).min()
pr_ = lambda s: f"full {s[0]:6.1%} {s[1]:4.2f} | IS {s[2]:6.1%} {s[3]:4.2f} | OOS {s[4]:6.1%} {s[5]:4.2f} | ex10 {s[6]:4.2f}"
print(f"baseline main + VIX gate: {pr_(s0)} DD {dd(e0):.1%}")
vix = lag(fred('VIXCLS')); q = C['QQQ'].pct_change().reindex(ix).fillna(0).to_numpy() - bv
for lo, hi in ((0, 13), (13, 15), (15, 20), (20, 30), (30, 99)):
    m = (vix >= lo) & (vix < hi)
    print(f"VIX {lo}-{hi}: {m.mean():4.0%} of days | stack excess Sharpe {sha(Gv[m]):5.2f} ann {Gv[m].mean() * 252:+6.1%} | "
          f"QQQ excess Sharpe {sha(q[m]):5.2f} ann {q[m].mean() * 252:+6.1%} | corr {np.corrcoef(Gv[m], q[m])[0, 1]:+.2f}")
obj_main = objp
obj_keep = lambda e: sha(e) if ocg(e) >= g0 else -1e9 + ocg(e)


def test(lbl, G):
    global objp
    e = evp(W, G, vixm); print(f"\n== {lbl} | main weights: {pr_(st(e))} DD {dd(e):.1%}")
    for nm, ob in (('keep return', obj_keep), ('main objective', obj_main)):
        objp = ob; w, _ = fitw(G, vixm, w=W.copy()); e = evp(w, G, vixm); s = st(e)
        ok = s[0] >= s0[0] - 1e-9 and s[1] >= 3.0
        print(f"  {nm:15s} {pr_(s)} DD {dd(e):6.1%} | {'PASS' if ok else 'no  '} | " + " ".join(f"{v:.2f}" for v in w))
        if ok: print("    by year Sharpe: " + " ".join(f"{y}: {sha(e[ix.year == y]):.2f}" for y in sorted(set(ix.year))))


for th in (13, 15, 17):
    for f in (.25, .5):
        sw = f * (vix < th); test(f"a. VIX < {th}: {f:.0%} of stack in QQQ (on {np.mean(vix < th):.0%} of days)",
                                  (1 - sw) * Gv + sw * q - np.abs(np.diff(sw, prepend=0)) * 2e-4)
for th in (1.0, 1.05):
    for k in (.5, .75):
        test(f"b. stack x{k} after VIX/VIX3M > {th}", np.where(ratio > th, k, 1.) * Gv)
