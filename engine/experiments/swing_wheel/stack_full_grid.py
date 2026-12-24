# User ask (2026-12-23): simple best (c0 + regime sleeve + flagship .2 + BTC .1) plus calendar + shells + other techniques
# (QQQ weekly put ratio 1x2, best options stream of stack_opt_streams), and a QQQ-200d rotation of the weights.
# Weights picked on IS 2020-03..2023 only; OOS 2024+ untouched. Gross above 1 charged DTB3+1.5%.
import itertools
src = open('engine/experiments/swing_wheel/stack_opt_streams.py').read()
exec(src[:src.index('X = {}')])
C, S = load('QQQ')
PR = run(C, S, [(1, 'P', .99), (-2, 'P', .96)], 7, weekly(daily)).reindex(sess).fillna(0); PR = PR * .10 / (PR[IS].std() * 252 ** .5)
core = {c: G[k].pct_change().fillna(0).reindex(sess).fillna(0) for c, k in
        (('c0', 'A+3D c0 a1.0 m1 vix>13 mid'), ('c3', 'A+3D c3 a1.0 m1 vix>13 fill 0.50'))}
core = {c: (1 - S5 * Ns) * s + S5 * Rs for c, s in core.items()}   # regime sleeve 12%/3%
def mk(c, w, s, f, b, p): return w * core[c] + s * SH + f * FL + b * BTC + p * PR - max(w + s + f + b + p - 1, 0) * mr
def show(n, r):
    x = r[P]; print(f"{n:52s} all {fmt(x)}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}  w/o best 10 {sh(x.drop(x.nlargest(10).index)):.2f}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))
grid = list(itertools.product(('c0', 'c3'), (.7, 1.0), (0, .2, .3), (0, .1, .2), (0, .1), (0, .1, .25)))
res = sorted(grid, key=lambda g: -sh(mk(*g)[IS]))
lab = lambda g: f"{g[0]} core {g[1]} shells {g[2]} flag {g[3]} BTC {g[4]} putratio {g[5]}"
show('ref: c0 core 1 flag .2 BTC .1', mk('c0', 1, 0, .2, .1, 0))
show('ref: flagship mix (c3 .7, shells .3, flag .1, BTC .1)', mk('c3', .7, .3, .1, .1, 0))
for c in ('c0', 'c3'):
    g = next(g for g in res if g[0] == c); show(f'best on IS {c}: ' + lab(g), mk(*g))
print('top 10 on IS:'); [show('  ' + lab(g), mk(*g)) for g in res[:10]]
# rotation: separate best weights for QQQ above / below 200d, each picked on IS days of that regime
r = pd.Series(0.0, index=sess)
for reg in (True, False):
    msk = (up.reindex(sess).fillna(False) == reg)
    g = max(grid, key=lambda g: sh(mk(*g)[IS][msk[IS]]))
    print(('up  ' if reg else 'down') + ' pick: ' + lab(g)); r[msk] = mk(*g)[msk]
show('rotation by QQQ 200d', r)
