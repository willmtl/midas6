"""Final QQQ wheel, new puts only when the variance risk premium is rich vs only when it is not, read at the close:
VRP = prior-day VXN (FRED VXNCLS lag 1, QQQ 30d implied) minus QQQ 20-day realized vol (annualized, %). Gates: VRP > 0, VRP > 1y
median, VXN / RV20 > 1y median, VRP rising over 5d. Same frame as wheel_gates10.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_vrp_gate.py"""
src = open('engine/experiments/wheel_gates10.py').read()
exec(src[:src.index('C = {')])
vxn = data.fred('VXNCLS').shift(1).reindex(sess).ffill()   # FRED posts the next day: yesterday's VXN close
rv = np.log(c).diff().rolling(20).std() * np.sqrt(252) * 100
vrp, ratio = vxn - rv, vxn / rv
C = {'VRP > 0': nan(vrp > 0, vrp),
     'VRP > 1y median': nan(med(vrp), vrp.rolling(252, min_periods=126).median()),
     'VXN/RV20 > 1y median': nan(med(ratio), ratio.rolling(252, min_periods=126).median()),
     'VRP up over 5d': nan(vrp > vrp.shift(5), vrp.shift(5))}
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':34s} {run()}")
for k, m in C.items():
    m = m.reindex(sess)
    yes, no = (m == 1) | m.isna(), (m == 0) | m.isna()
    print(f"  {'puts only ' + k:40s} {run(puts=~skip & yes)}   ({(m == 1).mean() * 100:.0f}% of days)")
    print(f"  {'puts only NOT ' + k:40s} {run(puts=~skip & no)}", flush=True)
