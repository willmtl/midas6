# Best mix when margin is allowed but liquidation is not (2026-12-23): IS-fit weights (2020-23) under the constraint
# equity / requirement >= 1 after an overnight QQQ gap of -40% (and >= 1.5 after -20%), scored OOS 2024+.
# 'base' as an overlay = leveraging the base itself. Reuses liquidation_all.py (S rates, Z streams, best_mix_regime).
# shortcut: base gap loss = 1.25 x |gap| (25% at -20%, stack_strategy.html sec 4), other streams beta x gap (VIX short
# fixed -100%), notionals fixed through the gap. Upgrade: replay the option book through liquidation_model.py.
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('engine/experiments/swing_wheel/liquidation_all.py').read())
S['base'] = (1.20, 0, .25, 0, None)
cols = ['base'] + pos
B = {k: Z[k].cov(q) / q.var() for k in cols}
def cover(w, g):  # base weight 1 plus w (w['base'] = extra leverage)
    loss = 1.25 * -g * (1 + w[0]) + sum(x * (S[k][4] if S[k][4] is not None else -B[k] * g) for k, x in zip(cols[1:], w[1:]))
    req = .25 * 1.20 * (1 + w[0]) + sum(x * (S[k][0] * S[k][2] + S[k][1] * S[k][3]) for k, x in zip(cols[1:], w[1:]))
    return (1 - loss) / req
LIM = -.40
ok = lambda w: cover(w, LIM) >= 1 and cover(w, -.20) >= 1.5
def fit(Zs, step=.05, cap=1.0, lever=True):
    O = Zs.values; w = np.zeros(O.shape[1]); best = sh(pd.Series(O[:, 0]))
    while True:
        cands = []
        for i in range(len(w)):
            for d in (step, -step):
                v = w + d * np.eye(len(w))[i]
                if 0 <= v[i] <= cap + 1e-9 and (lever or i) and ok(v): cands.append((sh(pd.Series(O[:, 0] + O @ v - SP * v.sum())), i, d))
        if not cands: return w
        s_, i, d = max(cands)
        if s_ <= best + 1e-4: return w
        best = s_; w[i] += d
def show2(name, w):
    ex = Z['base'] + Z[cols] @ w - SP * w.sum()
    print(f"{name:30s} all {stats(ex)} | IS {stats(ex[IS])} | OOS {stats(ex[OOS])} | cover -20% {cover(w, -.2):.2f}x {LIM*100:.0f}% {cover(w, LIM):.2f}x"
          + " | " + ', '.join(f"{k} {x:.2f}" for k, x in zip(cols, w) if x > .01))
show2('base (no margin)', np.zeros(len(cols)))
for L_ in (.25, .5, 1.0):
    w = np.zeros(len(cols)); w[0] = L_
    show2(f"base levered +{L_:.2f}", w) if ok(w) else print(f"base levered +{L_:.2f}: fails the gap constraint ({cover(w, -.4):.2f}x at -40%)")
show2('IS-fit, liquidation-safe', fit(Z.loc[IS, cols]))
show2('IS-fit, safe, no base lever', fit(Z.loc[IS, cols], lever=False))
for LIM in (-.30, -.25):   # 'no call down to LIM' looser than -40% (QQQ worst day about -12%, 1987 S&P -20%)
    for L_ in (.25, .5):
        w = np.zeros(len(cols)); w[0] = L_
        show2(f"base levered +{L_:.2f}", w) if ok(w) else print(f"base levered +{L_:.2f}: fails ({cover(w, LIM):.2f}x at {LIM*100:.0f}%)")
    show2(f"IS-fit, safe to {LIM*100:.0f}%", fit(Z.loc[IS, cols]))
# no shorts (2026-12-23, the user): long-only overlays, BTC at fixed weights, then an IS-fit on long-only streams
LIM = -.30
for b_ in (.05, .10, .15, .20, .30):
    w = np.zeros(len(cols)); w[cols.index('btc 20d trend')] = b_
    show2(f"base + btc {b_:.2f}", w) if ok(w) else print(f"base + btc {b_:.2f}: fails")
longs = ['base'] + [c for c in pos if S[c][1] == 0]
print("long-only candidates:", ', '.join(longs))
w = fit(Z.loc[IS, cols].mul(pd.Series({c: c in longs for c in cols}), axis=1))
show2("IS-fit, long-only, safe to -30%", w * np.array([c in longs for c in cols]))
