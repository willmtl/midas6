# Using the 6%+ up-day finding (stack_sleeve500.md; user, 2026-12-24: "how do we use this information especially the 6%+").
# A: current 4%-day top-100 sleeve (30%) plus a second sleeve of 6%+ days in ranks 101-500 with its own slots and weight w,
#    both funded from the stack. B: replace the current sleeve with a 6%+ one. Same shortcuts as stack_sleeve500.py.
src = open('engine/experiments/swing_wheel/stack_sleeve500.py').read()
exec(src[:src.index('V = {')])
cur = T[T.entry == 'pullback10']
lo6, lo6f = ~X.top100 & (X.day >= .06), ~X.top100 & (X.day >= .06) & X.filt
sl = lambda g, S: sleeve(g[g.d_in.isin(sess)].sort_values('d_in'), S)
R1, N1 = sl(cur, 5)
ADD = {f'6%+ ranks 101-500{" filtered" if f else ""}, {S} slots, {w:.0%}': (sl(X[m], S), w)
       for f, m in ((False, lo6), (True, lo6f)) for S in (3, 5) for w in (.1, .2, .3)}
REP = {'6%+ top 100': sl(X[X.top100 & (X.day >= .06)], 5), '6%+ top 100 filtered': sl(X[X.top100 & (X.day >= .06) & X.filt], 5),
       '6%+ top 500 filtered': sl(X[(X.day >= .06) & X.filt], 5),
       '4%+ top 100 + 6%+ ranks 101-500 filtered, shared 5 slots': sl(pd.concat([cur, X[lo6f]]), 5)}
print(f"\n{'':66s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for nm, src_ in (('A+3D c3 a1.0 m1 cal vix>13', G), ('A+3D c0 a1.5 m2 mid', G2)):
    sr = src_[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    print(f"{nm[5:] + ' alone':66s} {st(eq(sr))}")
    print(f"{'  + current 4% top-100 sleeve':66s} {st(eq((1 - .3 * N1) * sr + .3 * R1))}")
    for k, ((R2, N2), w) in ADD.items():
        x = (1 - .3 * N1 - w * N2) * sr + .3 * R1 + w * R2
        print(f"{'  + current + ' + k:66s} {st(eq(x))}  both open max {(.3 * N1 + w * N2).max():.0%}")
    for k, (R_, N_) in REP.items():
        print(f"{'  replace: ' + k:66s} {st(eq((1 - .3 * N_) * sr + .3 * R_))}")
