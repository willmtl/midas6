"""Goal round 12 (user 2026-12-26: Sharpe 3+ without leverage or margin, without lowering return; "keep searching new streams").
Real bills. Baseline main + VIX gate 69.8% / 2.85. Per-overlay daily sizing on top of the VIX gate (rounds 4 and 10 scaled only the
stack or the BTC legs):
  a. inverse vol: overlay j x clip(median vol_j / trailing 63d vol_j, lo, hi)
  b. overlay momentum: overlay j x clip(1 + k * trailing 126d Sharpe_j / 2, .5, 1.5)
Trailing stats use returns through the prior day. Capital stays capped at 1 by evp (kk), so no margin.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round12.py > engine/reports/goal_round12.txt"""
src = open('engine/experiments/swing_wheel/goal_rotation_shares.py').read()
exec(src[:src.index('run("all trades, cap')])

W = np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44])
e0 = evp(W, Gv, vixm); s0 = st(e0); g0 = ocg(e0[IS])
dd = lambda x: (np.cumprod(1 + x + bv) / np.maximum.accumulate(np.cumprod(1 + x + bv)) - 1).min()
pr_ = lambda s: f"full {s[0]:6.1%} {s[1]:4.2f} | IS {s[2]:6.1%} {s[3]:4.2f} | OOS {s[4]:6.1%} {s[5]:4.2f} | ex10 {s[6]:4.2f}"
print(f"baseline main + VIX gate: {pr_(s0)} DD {dd(e0):.1%}")
obj_main = objp
obj_keep = lambda e: sha(e) if ocg(e) >= g0 else -1e9 + ocg(e)
P = pd.DataFrame(Ov, index=ix)


def test(lbl, M_):
    global objp
    e = evp(W, Gv, M_); print(f"\n== {lbl} | main weights: {pr_(st(e))} DD {dd(e):.1%}")
    for nm, ob in (('keep return', obj_keep), ('main objective', obj_main)):
        objp = ob; w, _ = fitw(Gv, M_, w=W.copy()); e = evp(w, Gv, M_); s = st(e)
        ok = s[0] >= s0[0] - 1e-9 and s[1] >= 3.0
        print(f"  {nm:15s} {pr_(s)} DD {dd(e):6.1%} | {'PASS' if ok else 'no  '} | " + " ".join(f"{v:.2f}" for v in w))
        if ok: print("    by year Sharpe: " + " ".join(f"{y}: {sha(e[ix.year == y]):.2f}" for y in sorted(set(ix.year))))


vol = P.rolling(63, min_periods=21).std().shift(1)
rel = (vol.expanding(63).median() / vol).replace([np.inf, -np.inf], np.nan).fillna(1).to_numpy()  # expanding median: no look-ahead
for lo, hi in ((.5, 1.5), (.5, 2), (.25, 2)):
    test(f"a. inverse vol clip {lo}-{hi}", vixm * np.clip(rel, lo, hi))
m126 = (P.rolling(126, min_periods=63).mean() / P.rolling(126, min_periods=63).std() * 252 ** .5).shift(1).fillna(0).to_numpy()
for k in (.25, .5, 1):
    test(f"b. overlay momentum k {k}", vixm * np.clip(1 + k * m126 / 2, .5, 1.5))
