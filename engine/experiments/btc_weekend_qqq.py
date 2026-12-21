"""Does Bitcoin's weekend move (Friday to Sunday UTC daily closes, while US equities are shut) predict QQQ on Monday
(Friday close to Monday open = not tradable; Monday open to close; Monday close to Friday close = tradable)? Correlation and t of the slope, top/bottom
quintile means, first / second half (Polygon crypto bars start 2024-12). If it does, try it as a Monday put gate on the final wheel."""
import numpy as np
import pandas as pd
from engine import data

btc, q = data.bars('X:BTCUSD', '2017-01-01'), data.bars('QQQ', '2017-01-01')
bc = btc.close
rows = []
for i in range(1, len(q)):
    d, p = q.index[i], q.index[i - 1]
    if (d - p).days < 3:   # Monday (or the day after a long weekend) only
        continue
    a, b = bc.get(p), bc.get(d - pd.Timedelta(days=1))
    if a is None or b is None:
        continue
    if i + 4 >= len(q):   # rest of the week not yet in the data (data end): skip, not a truncated return
        continue
    nx = q.index[i + 4]
    rows.append((d, b / a - 1, q.open[d] / q.close[p] - 1, q.close[d] / q.open[d] - 1, q.close[nx] / q.close[d] - 1))
df = pd.DataFrame(rows, columns=['day', 'btc', 'gap', 'mon_oc', 'rest_wk']).set_index('day')
print(f"weekends {len(df)}, from {df.index[0]:%Y-%m-%d}; btc weekend sd {df.btc.std():.2%}")
h = np.arange(len(df)) < len(df) // 2
for name, m in (('all', h | ~h), ('1st half', h), ('2nd half', ~h)):
    x = df[m]
    qn = pd.qcut(x.btc, 5, labels=False)
    out = []
    for y in ('gap', 'mon_oc', 'rest_wk'):
        c = x.btc.corr(x[y])
        t = c * np.sqrt((len(x) - 2) / (1 - c * c))
        out.append(f"{y} corr {c:+.3f} t {t:+.2f} q1 {x[y][qn == 0].mean():+.2%} q5 {x[y][qn == 4].mean():+.2%}")
    print(f"  {name:10s} n {len(x)} | " + ' | '.join(out), flush=True)
