# live stack + pullback swing sleeve (5 x 6%, funded from the stack while open) + shell short book (auditor_scan.book, $5+,
# SPY hedged, 2% a trade, 126 sessions), daily-rebalanced blend. Goal: Sharpe 3 (user, 2026-12-21).
from engine.experiments import auditor_scan as A
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
sr = E.pct_change().fillna(0).reindex(sess).fillna(0)
R, N = sleeve(T[T.entry == 'pullback10'], 5); b = (1 - .3 * N) * sr + .3 * R
df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
eq = lambda r: CAP * (1 + r).cumprod()
print(f"{'stack + sleeve':34s} {st(eq(b))}")
for fee in (0.0, 0.20, 0.40):
    s = A.book(clean, 2015, fee=fee)[0].pct_change().reindex(sess).fillna(0)
    for w in (.2, .3, .4, .5):
        x = (1 - w) * b + w * s
        print(f"{f'+ shells {w:.0%} fee {fee:.0%}':34s} {st(eq(x))}")
    yr = ((1 + (.7 * b + .3 * s)).groupby(sess.year).prod() - 1) * 100
    print(f"  30% fee {fee:.0%} by year: " + ' '.join(f"{y} {v:.1f}" for y, v in yr.items()))
