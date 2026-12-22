"""Final QQQ wheel, new puts only when a VVIX (CBOE vol of VIX) condition holds vs only when it does not, read at the
close: VVIX vs its 1y median, VVIX/VIX vs its 1y median, VVIX > 110, VVIX up over 5 days. Same frame as wheel_gates10.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_vvix_gate.py"""
from engine import tv
src = open('engine/experiments/wheel_gates10.py').read()
exec(src[:src.index('C = {')])
vv = tv.bars('CBOE:VVIX').close.pipe(lambda s: s.set_axis(s.index.normalize())).reindex(sess).ffill()   # fetch: deck-stack exec tv -- /repo/tv/tv_fetch.js CBOE:VVIX D 2000
r = vv / tv.bars('CBOE:VIX').close.pipe(lambda s: s.set_axis(s.index.normalize())).reindex(sess).ffill()   # same-close VIX (FRED VIXCLS posts a day late)
C = {'VVIX > 1y median': nan(med(vv), vv.rolling(252, min_periods=126).median()),
     'VVIX/VIX > 1y median': nan(med(r), r.rolling(252, min_periods=126).median()),
     'VVIX > 110': nan(vv > 110, vv),
     'VVIX up over 5d': nan(vv > vv.shift(5), vv.shift(5))}
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':34s} {run()}")
for k, m in C.items():
    m = m.reindex(sess)
    yes, no = (m == 1) | m.isna(), (m == 0) | m.isna()
    print(f"  {'puts only ' + k:40s} {run(puts=~skip & yes)}   ({(m == 1).mean() * 100:.0f}% of days)")
    print(f"  {'puts only NOT ' + k:40s} {run(puts=~skip & no)}")
