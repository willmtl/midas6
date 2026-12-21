# Sharpe 4 without shorts: guarded stack + pullback sleeve (vol>40% -> 50%, 0.2% switch cost) + RSI(2) 15-ETF dip-buy, daily rebalance.
# Raw Sharpe (as everywhere) and excess-of-bills Sharpe (DTB3 subtracted).
s2 = open('engine/experiments/swing_wheel/swing_sleeve.py').read(); exec(s2[:s2.index('print(')])
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
R6, N6 = sleeve(T[T.entry == 'pullback10'], 5); b = (1 - .3 * N6) * E.pct_change().fillna(0).reindex(sess).fillna(0) + .3 * R6
qr = q.reindex(sess).pct_change().fillna(0); vol5 = qr.rolling(5).std() * 252 ** .5
g = pd.Series(np.where((vol5 > .4).shift(1).fillna(False), .5, 1.), sess); gb = g * b - .002 * g.diff().abs().fillna(0)
src = open('engine/experiments/swing_wheel/long_only_streams2.py').read(); exec(src[:src.index('mr5 = mr(EQ5, R)')])
m = mr(BRD, R)[0]
ix = gb.index.intersection(m.index); gb, m, f = gb[ix], m.reindex(ix).fillna(0), rf.reindex(ix).fillna(0)
for w in (0, .2, .3, .4, .5):
    x = (1 - w) * gb + w * m; e = x - f
    print(f"stack+sleeve guarded {1 - w:.0%} + RSI2 15 ETFs {w:.0%}: {st(x)} | excess Sharpe {shp(e):.2f} (IS {shp(e[:'2023']):.2f}, OOS {shp(e['2024':]):.2f})")
