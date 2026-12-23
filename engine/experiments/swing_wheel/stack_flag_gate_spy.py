# User ask (2026-12-23): gate flagship on SPY (and IWM, small caps) instead of QQQ, inside the QQQ-200d rotation; weights fixed (no refit).
# Gates use yesterday's close.
src = open('engine/experiments/swing_wheel/stack_full_grid.py').read()
exec(src[:src.index('grid =')])
upm = up.reindex(sess).fillna(False).astype(bool)
UP, DN = ('c3', .7, .3, .1, .1, 0), ('c3', .7, .2, 0, 0, .25)
import yfinance as yf
yd = yf.download(['SPY', 'IWM'], start='2015-01-01', auto_adjust=True, progress=False)['Close']
gates = {'none (current rotation)': pd.Series(True, index=sess)}
for tk in ('SPY', 'IWM'):
    s = yd[tk].dropna(); m50, m100, m200 = (s.rolling(n).mean() for n in (50, 100, 200))
    for n, g in (('> 200d', s > m200), ('> 100d', s > m100), ('> 50d', s > m50), ('50d > 200d', m50 > m200)):
        gates[f'{tk} {n}'] = g.reindex(sess, method='ffill')
for n, g in gates.items():
    g = g.shift(1).fillna(False).astype(bool)
    def mkg(c, w, s, f, b, p):   # flagship weight off when gate is off; its slot stays in cash
        return w * core[c] + s * SH + f * FL * g + b * BTC + p * PR - max(w + s + f + b + p - 1, 0) * mr
    r = mkg(*DN).where(~upm, mkg(*UP))
    show(n, r); print(f"   flagship on {g[P].mean()*100:.0f}% of days | 2026-07..11 mix {(1+r['2026-07':'2026-11-30']).prod()*100-100:.1f}%")
