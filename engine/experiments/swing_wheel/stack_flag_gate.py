# User ask (2026-12-23): why hold flagship (beta 0.47 to SPY) while SPY drifts down? Faster gates on flagship only, inside the
# QQQ-200d rotation of stack_full_grid.py with its IS-picked weights fixed (no refit). Gates use yesterday's close.
src = open('engine/experiments/swing_wheel/stack_full_grid.py').read()
exec(src[:src.index('grid =')])
upm = up.reindex(sess).fillna(False).astype(bool)
UP, DN = ('c3', .7, .3, .1, .1, 0), ('c3', .7, .2, 0, 0, .25)
qs = q.reindex(sess, method='ffill')
eq = (1 + FL[FL.index <= '2026-12-01']).cumprod().reindex(sess, method='ffill')
gates = {'none (current rotation)': pd.Series(True, index=sess),
         'QQQ > 50d': qs > qs.rolling(50).mean(), 'QQQ > 100d': qs > qs.rolling(100).mean(),
         'QQQ 50d > 200d': qs.rolling(50).mean() > qs.rolling(200).mean(),
         'flagship equity > its 50d': eq > eq.rolling(50).mean(), 'flagship equity > its 100d': eq > eq.rolling(100).mean()}
for n, g in gates.items():
    g = g.shift(1).fillna(False).astype(bool)
    def mkg(c, w, s, f, b, p):   # flagship weight off when gate is off; its slot stays in cash
        return w * core[c] + s * SH + f * FL * g + b * BTC + p * PR - max(w + s + f + b + p - 1, 0) * mr
    r = mkg(*DN).where(~upm, mkg(*UP))
    show(n, r); print(f"   flagship on {g[P].mean()*100:.0f}% of days | 2026-07..11 mix {(1+r['2026-07':'2026-11-30']).prod()*100-100:.1f}%")
