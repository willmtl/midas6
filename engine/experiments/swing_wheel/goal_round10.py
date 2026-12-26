"""Goal round 10 (user 2026-12-26: Sharpe 3+ without leverage or margin, without lowering return; "keep searching new streams").
Real bills. Baseline main + VIX gate 69.8% / 2.85. Idea: the BTC sleeves (gated + ungated, 20% each) carry much of the mix's
risk and BTC volatility clusters; scale both by min(1, target / BTC 20-held-day realized vol, prior day), freed capital to the
stack (evp: activity scales too). Unit BTC return = sleeve return / its position on held days (shortcut: the sleeve's 0.3%
switch cost leaks into it). Refits: "keep return" (max IS Sharpe s.t. IS growth >= main) and main objective.
Pass = full CAGR >= main AND full Sharpe >= 3.0; then OOS, ex best 10 days, by year.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round10.py > engine/reports/goal_round10.txt"""
src = open('engine/experiments/swing_wheel/goal_rotation_shares.py').read()
exec(src[:src.index('run("all trades, cap')])

W = np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44])
e0 = evp(W, Gv, vixm); s0 = st(e0); g0 = ocg(e0[IS])
dd = lambda x: (np.cumprod(1 + x + bv) / np.maximum.accumulate(np.cumprod(1 + x + bv)) - 1).min()
pr_ = lambda s: f"full {s[0]:6.1%} {s[1]:4.2f} | IS {s[2]:6.1%} {s[3]:4.2f} | OOS {s[4]:6.1%} {s[5]:4.2f} | ex10 {s[6]:4.2f}"
print(f"baseline main + VIX gate: {pr_(s0)} DD {dd(e0):.1%}")
cols = list(O.columns); jb = [cols.index('btc sleeve gated'), cols.index('btc sleeve')]
pos = B['pos btc sleeve'].to_numpy(); ru = pd.Series(np.where(pos > 0, B['btc sleeve'].to_numpy() / np.where(pos > 0, pos, 1), np.nan), ix)
vol = ru.dropna().rolling(20).std().mul(252 ** .5).reindex(ix).ffill().shift().to_numpy()
print(f"BTC realized vol (held days, 20d): median {np.nanmedian(vol):.0%}, p10 {np.nanquantile(vol, .1):.0%}, p90 {np.nanquantile(vol, .9):.0%}")
obj_main = objp
obj_keep = lambda e: sha(e) if ocg(e) >= g0 else -1e9 + ocg(e)
for tgt in (None, .4, .5, .6, .8):
    sc = np.ones(len(ix)) if tgt is None else np.nan_to_num(np.minimum(1, tgt / vol), nan=1.)
    Ov, Av = O0.copy(), A0.copy()
    for c in jb: Ov[:, c] *= sc; Av[:, c] *= sc
    e = evp(W, Gv, vixm); print(f"\n== BTC vol target {tgt}: mean scale {sc[pos > 0].mean():.2f} | main weights: {pr_(st(e))} DD {dd(e):.1%}")
    for nm, ob in (('keep return', obj_keep), ('main objective', obj_main)):
        objp = ob; w, _ = fitw(Gv, vixm, w=W.copy()); e = evp(w, Gv, vixm); s = st(e)
        ok = s[0] >= s0[0] - 1e-9 and s[1] >= 3.0
        print(f"  {nm:15s} {pr_(s)} DD {dd(e):6.1%} | {'PASS' if ok else 'no  '} | " + " ".join(f"{v:.2f}" for v in w))
        if ok: print("    by year Sharpe: " + " ".join(f"{y}: {sha(e[ix.year == y]):.2f}" for y in sorted(set(ix.year))))
