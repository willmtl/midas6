"""Final QQQ wheel, new puts only when an implied-correlation or short-dated VIX condition holds vs only when it does
not, read at the close: CBOE COR1M / COR3M (S&P 500 implied correlation) vs 1y median and 5-day change, VIX9D/VIX
above 1 (short-term stress) and vs its 1y median. Same frame as wheel_gates10 / wheel_vvix_gate.
  deck-stack exec tv -- /repo/tv/tv_fetch.js CBOE:COR1M D 2000   (also CBOE:COR3M, CBOE:VIX9D)"""
from engine import tv
src = open('engine/experiments/wheel_gates10.py').read()
exec(src[:src.index('C = {')])
s = lambda sym: tv.bars(sym).close.pipe(lambda x: x.set_axis(x.index.normalize())).reindex(sess).ffill()
c1, c3, r9 = s('CBOE:COR1M'), s('CBOE:COR3M'), s('CBOE:VIX9D') / s('CBOE:VIX')
C = {'COR1M > 1y median': nan(med(c1), c1.rolling(252, min_periods=126).median()),
     'COR3M > 1y median': nan(med(c3), c3.rolling(252, min_periods=126).median()),
     'COR1M up over 5d': nan(c1 > c1.shift(5), c1.shift(5)),
     'VIX9D > VIX': nan(r9 > 1, r9),
     'VIX9D/VIX > 1y median': nan(med(r9), r9.rolling(252, min_periods=126).median())}
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':34s} {run()}")
for k, m in C.items():
    m = m.reindex(sess)
    yes, no = (m == 1) | m.isna(), (m == 0) | m.isna()
    print(f"  {'puts only ' + k:40s} {run(puts=~skip & yes)}   ({(m == 1).mean() * 100:.0f}% of days)")
    print(f"  {'puts only NOT ' + k:40s} {run(puts=~skip & no)}")
