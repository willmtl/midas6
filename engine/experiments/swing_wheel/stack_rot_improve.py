# User ask (2026-12-23): improve the QQQ-200d rotation (stack_full_grid.py, 3.20 / OOS 2.74). (1) Down-regime stream: put ratio
# 1x2 vs safer 1x1 put spreads and other ratio strikes; (2) regime definition: QQQ/SPY 150/200/250d. Up weights fixed; Down
# weights re-picked on IS Down days only (same grid as stack_full_grid). OOS 2024+ untouched.
import yfinance as yf
src = open('engine/experiments/swing_wheel/stack_full_grid.py').read()
exec(src[:src.index('grid =')])
z = lambda s: (s * .10 / (s[IS].std() * 252 ** .5)).reindex(sess).fillna(0)
streams = {'put ratio 1x2 1/4% (current)': PR}
for n, legs in (('put spread 1x1 1/4%', [(1, 'P', .99), (-1, 'P', .96)]), ('put spread 1x1 2/6%', [(1, 'P', .98), (-1, 'P', .94)]),
                ('put ratio 1x2 1/3%', [(1, 'P', .99), (-2, 'P', .97)]), ('put ratio 1x2 2/5%', [(1, 'P', .98), (-2, 'P', .95)]),
                ('short put 4%', [(-1, 'P', .96)])):
    streams[n] = z(run(C, S, legs, 7, weekly(daily)))
UP = ('c3', .7, .3, .1, .1)
def mk2(w, s, f, b, p, X): return w * core['c3'] + s * SH + f * FL + b * BTC + p * X - max(w + s + f + b + p - 1, 0) * mr
spy = yf.download('SPY', start='2015-01-01', auto_adjust=True, progress=False)['Close'].squeeze()
def regime(px, n): return (px > px.rolling(n).mean()).reindex(sess, method='ffill').shift(1).fillna(False).astype(bool)
qq = q.copy()
def rot(upm, X, tag):
    dg = [(w, s, f, b, p) for w in (.7, 1.0) for s in (0, .2, .3) for f in (0, .1) for b in (0, .1) for p in (0, .1, .25, .4)]
    g = max(dg, key=lambda g: sh(mk2(*g, X)[IS][~upm[IS]]))
    r = mk2(*g, X).where(~upm, mk2(*UP[1:], 0, X)); show(tag, r); print(f"   down pick core {g[0]} shells {g[1]} flag {g[2]} BTC {g[3]} stream {g[4]} | down days {(~upm[P]).mean()*100:.0f}%")
print('== Down-regime stream (QQQ 200d) ==')
for n, X in streams.items(): rot(regime(qq, 200), X, n)
print('== Regime definition (put ratio 1x2 1/4%) ==')
for n, px, d in (('QQQ 150d', qq, 150), ('QQQ 200d', qq, 200), ('QQQ 250d', qq, 250), ('SPY 150d', spy, 150), ('SPY 200d', spy, 200), ('SPY 250d', spy, 250)):
    rot(regime(px, d), PR, n)
