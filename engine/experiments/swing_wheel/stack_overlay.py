# live stack + pullback sleeve (5 x 6%), then exposure overlays known the day before (no leverage, cash earns 0):
# vol target on the book's own 20d vol, QQQ 200d / 50d trend, book drawdown cut. Goal: Sharpe 3 (user, 2026-12-21).
# shortcut: daily exposure change on an options book (real resize only at weekly rolls); upgrade if a row reaches 3.
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
sr = E.pct_change().fillna(0).reindex(sess).fillna(0)
R, N = sleeve(T[T.entry == 'pullback10'], 5); b = (1 - .3 * N) * sr + .3 * R
qs = q.reindex(sess).ffill()
eq = lambda r: CAP * (1 + r).cumprod()
rows = [('stack + sleeve', b), ('stack alone', sr)]
vol = b.rolling(20).std().shift() * 252 ** .5
for tv in (.08, .10, .12, .15): rows.append((f'vol target {tv:.0%}', (tv / vol).clip(0, 1).fillna(1) * b))
for n in (50, 200):
    up = (qs > qs.rolling(n).mean()).shift().fillna(True)
    for x in (0, .5): rows.append((f'QQQ<{n}d -> {x:.0%}', b.where(up, x * b)))
dd = (eq(b) / eq(b).cummax().clip(lower=CAP) - 1).shift().fillna(0)
for c in (-.03, -.05): rows.append((f'book DD<{c:.0%} -> 50%', b.where(dd > c, .5 * b)))
for lbl, r in rows: print(f"{lbl:28s} {st(eq(r))}   exposure {(r.abs() / b.abs().replace(0, np.nan)).mean()*100:.0f}%")
# beta hedge: short h x (60d beta, known the day before) of QQQ against the book
qr = qs.pct_change().fillna(0)
beta = (b.rolling(60).cov(qr) / qr.rolling(60).var()).shift().fillna(0)
print(f"book beta to QQQ: mean {beta.mean():.2f}, corr {b.corr(qr):.2f}")
for h in (.25, .5, .75, 1.0): print(f"{f'beta hedge {h:.0%}':28s} {st(eq(b - h * beta * qr))}")
