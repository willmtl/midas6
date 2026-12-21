# The QQQ 5d-vol guard (vol > th at prior close -> piece at 50% next day, 0.2% of moved weight per switch) on each strategy alone and in the blend.
src = open('engine/experiments/swing_wheel/stack_tail_guard.py').read()
exec(src[:src.index('for lbl, bad')])
Eall = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)
wh = Eall['wheel alone'].pct_change().fillna(0).reindex(sess).fillna(0)
def guard(r, th, cut=.5, c=.002):
    g = pd.Series(np.where((vol5 > th).shift(1).fillna(False), cut, 1.), sess); return g * r - c * g.diff().abs().fillna(0)
pieces = {'wheel alone': wh, 'stack': sr, 'sleeve (R, 6% slots)': .3 * R, 'stack + sleeve': b, 'shell shorts': s}
for k, r in pieces.items():
    print(f"{k:22s} no guard      {st(eq(r))}")
    for th in (.30, .40): print(f"{k:22s} guard vol>{th:.0%} {st(eq(guard(r, th)))}")
for w in (.4, .5, .6):
    for th in (.30, .40):
        print(f"blend shells {w:.0%} guard stack+shells vol>{th:.0%} {st(eq((1 - w) * guard(b, th) + w * guard(s, th)))}")
