# User favourite (2026-12-23): c0 a1 m1 + 4% sleeve (no calendar, no shells). Add-ons that need neither: sleeve slots 12%/3% by
# QQQ 200d, flagship f, BTC b (overlays margin-charged), sleeve on margin. IS 2020-03..2023 / OOS 2024+.
src = open('engine/experiments/swing_wheel/stack_new_streams.py').read()
exec(src[:src.index('yf = ns')])
sr = G['A+3D c0 a1.0 m1 vix>13 mid'].pct_change().fillna(0).reindex(sess).fillna(0)
def show(n, r):
    x = r[P]; print(f"{n:44s} all {fmt(x)}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}  w/o best 10 {sh(x.drop(x.nlargest(10).index)):.2f}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))
show('c0 alone', sr)
base = (1 - .3 * Ns) * sr + .3 * Rs; show('c0 + 4% sleeve (6%/slot)', base)
show('c0 + sleeve on margin', sr + .3 * Rs - .3 * Ns * mr)
reg = (1 - S5 * Ns) * sr + S5 * Rs; show('c0 + sleeve 12%/3% by QQQ 200d', reg)
for f, b in ((0, .1), (.1, 0), (.1, .1), (.2, .1), (.2, .2)):
    show(f'  + flagship {f} BTC {b}', reg + f * FL + b * BTC - (f + b) * mr)
