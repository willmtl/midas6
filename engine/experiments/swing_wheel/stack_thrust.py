# Breadth-thrust basket (stack_sleeve6 finding: the 6%+ edge sits on days when 10+ top-500 names enter at once, i.e. crash
# rebounds; on other days ranks 101-500 make ~+2%/trade with 20% losers). Entry is the pullback10 close, so the same-day count
# is known at entry. Basket: those trades, 10 slots, weight w, separate from the current 4%-day top-100 sleeve (30%).
# Alternative: QQQ for 21 sessions from the same days at weight w. Same shortcuts as stack_sleeve500.py.
src = open('engine/experiments/swing_wheel/stack_sleeve6.py').read()
exec(src[:src.index('ADD = {')])
X6 = X[X.day >= .06].copy(); X6['nday'] = X6.groupby('d_in').r.transform('size')
for k in (5, 10, 20):
    print(f"CLUSTER {k}+ days:", sorted({str(d.date()) for d in X6[X6.nday >= k].d_in}))
qr = D.bars('QQQ', '2016-01-01').adj_close.pct_change().reindex(sess).fillna(0)
def qqq(days, H=21):
    R, N = pd.Series(0.0, sess), pd.Series(0.0, sess)
    for d in days:
        if d not in sess: continue
        i = sess.get_loc(d); idx = sess[i + 1:i + 1 + H]; R[idx] = qr[idx]; N[idx] = 1
    return R, N
B = {}
for k in (5, 10, 20):
    g = X6[X6.nday >= k]
    for w in (.2, .3, .5):
        B[f'basket {k}+ names, 10 slots, {w:.0%}'] = (sl(g, 10), w)
        B[f'QQQ 21 sessions on {k}+ name days, {w:.0%}'] = (qqq(sorted(set(g.d_in))), w)
print(f"\n{'':66s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for nm, src_ in (('A+3D c3 a1.0 m1 cal vix>13', G), ('A+3D c0 a1.5 m2 mid', G2)):
    sr = src_[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    print(f"{nm[5:] + ' alone':66s} {st(eq(sr))}")
    print(f"{'  + current 4% top-100 sleeve':66s} {st(eq((1 - .3 * N1) * sr + .3 * R1))}")
    for k_, ((R2, N2), w) in B.items():
        print(f"{'  + current + ' + k_:66s} {st(eq((1 - .3 * N1 - w * N2) * sr + .3 * R1 + w * R2))}  days open {(N2 > 0).mean():.0%}")
