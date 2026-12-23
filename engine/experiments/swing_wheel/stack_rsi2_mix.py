# Live stack ("A+3D take 4x, wait", stack_equity.csv) + 4%-day swing sleeve (stack_mix_new.py) + RSI(2) carve-out (rsi2_live.py)
# + shell shorts, to add the RSI(2) sleeve to reports/stack_strategy.html section 5.
# shortcut: daily rebalance; sleeve and RSI(2) both funded from the stack while open, as stack_mix_new.py.
import engine.data as D_
_b = D_.bars; D_.bars = lambda tk, start="2019-01-01", end=None: _b(tk, start, end or "2026-12-20")   # same pinned cache as stack_mix_new.py
import yfinance as yf
from engine.experiments import auditor_scan as A
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
eq = lambda r: CAP * (1 + r).cumprod()
sr = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().reindex(sess).fillna(0)
R, N = sleeve(T[T.entry == 'pullback10'], 5)
df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
SH = A.book(clean, 2015, fee=0.20)[0].pct_change().reindex(sess).fillna(0)
E15 = ['SPY', 'QQQ', 'XLU', 'XLP', 'XLV', 'IWM', 'DIA', 'XLK', 'XLF', 'XLI', 'XLB', 'XLY', 'XLE', 'EFA', 'EEM']
C = yf.download(E15, start='2018-01-01', progress=False, auto_adjust=True)['Close']
d = C.diff(); rs = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=.5).mean() / (-d).clip(lower=0).ewm(alpha=.5).mean())
ent, ex = (rs < 10) & (C > C.rolling(200).mean()), C > C.rolling(5).mean()
H = pd.DataFrame(0.0, C.index, E15)
for a in E15:
    on = False
    for t in C.index:
        on = (on and not ex.at[t, a]) or (not on and ent.at[t, a]); H.at[t, a] = float(on)
W = H / 15
rr = ((W.shift() * C.pct_change()).sum(1) - 5e-4 * W.diff().abs().sum(1)).reindex(sess).fillna(0)
n2 = W.shift().sum(1).reindex(sess).fillna(0)
mix = {'stack alone': sr,
       '+ 4% sleeve': (1 - .3 * N) * sr + .3 * R,
       '+ RSI(2) carve-out': (1 - n2) * sr + rr,
       '+ 4% sleeve + RSI(2)': (1 - .3 * N - n2).clip(lower=0) * sr + .3 * R + rr}
mix['+ sleeve + RSI(2) + shells 30% fee 20%'] = .7 * mix['+ 4% sleeve + RSI(2)'] + .3 * SH
print(f"{'':44s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for k, v in mix.items():
    print(f"{k:44s} {st(eq(v))}")
print(f"corr stack/sleeve {sr.corr(R):.2f} stack/RSI2 {sr.corr(rr):.2f} sleeve/RSI2 {R.corr(rr):.2f}; RSI2 avg invested {n2.mean():.0%}, "
      f"stack weight < 0.5 on {((1 - .3 * N - n2) < .5).mean():.1%} of days")
b = mix['+ 4% sleeve + RSI(2)']; yr = ((1 + b).groupby(sess.year).prod() - 1) * 100
print("sleeve + RSI(2) by year: " + ' '.join(f"{y} {v:.1f}" for y, v in yr.items()))
