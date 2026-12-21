# Sharpe 4 needs a stronger or third uncorrelated stream: shell short book by holding period (fee 20%), alone and in the guarded blend.
src = open('engine/experiments/swing_wheel/guard_each.py').read()
exec(src[:src.index('pieces =')])
for hold in (21, 63, 126, 189, 252):
    sh = A.book(clean, 2015, fee=0.20, hold=hold)[0].pct_change().reindex(sess).fillna(0)
    print(f"hold {hold:3d} alone {st(eq(sh))}")
    for w in (.4, .5): print(f"hold {hold:3d} blend {w:.0%} {st(eq((1 - w) * guard(b, .40) + w * sh))}")
