"""Month-end pension rebalancing flow: when stocks beat bonds month-to-date, balanced funds sell stocks into the month
end (bigger at quarter end). Signal at the close 5 sessions before the last session of the month: SPY minus AGG
return since the prior month end. Outcome: SPY / QQQ return over the last 5 sessions and the first 3 of the next month
(the reversal window). Correlation, top-tercile minus bottom-tercile spread, month vs quarter ends. IS <= 2021 | OOS 2022+ (Polygon bars start 2017)."""
import numpy as np
import pandas as pd
from engine import data

px = pd.DataFrame({s: data.bars(s, '2004-01-01')['adj_close'] for s in ('SPY', 'AGG', 'QQQ')}).dropna()
last = px.groupby(px.index.to_period('M')).tail(1).index[:-1]
pos = {d: i for i, d in enumerate(px.index)}
rows = []
for k in range(1, len(last)):
    i0, i = pos[last[k - 1]], pos[last[k]]
    if i - 5 <= i0 or i + 3 >= len(px):
        continue
    s = px.iloc[i - 5] / px.iloc[i0] - 1
    rows.append({'d': last[k], 'q': last[k].month % 3 == 0, 'sig': s.SPY - s.AGG,
                 **{f'{t} into': px[t].iloc[i] / px[t].iloc[i - 5] - 1 for t in ('SPY', 'QQQ')},
                 **{f'{t} after': px[t].iloc[i + 3] / px[t].iloc[i] - 1 for t in ('SPY', 'QQQ')}})
df = pd.DataFrame(rows)
print(f"{len(df)} month ends {df.d.min():%Y-%m}..{df.d.max():%Y-%m}; signal = SPY-AGG MTD at T-5")


def line(g):
    hi, lo = g[g.sig >= g.sig.quantile(2 / 3)], g[g.sig <= g.sig.quantile(1 / 3)]
    out = []
    for c in ('SPY into', 'QQQ into', 'SPY after', 'QQQ after'):
        d = hi[c].mean() - lo[c].mean()
        se = np.sqrt(hi[c].var() / len(hi) + lo[c].var() / len(lo))
        out.append(f"{c} corr {g.sig.corr(g[c]):+.2f} hi-lo {d * 100:+.2f}% t {d / se:+.1f}")
    return ' | '.join(out)


for name, g in (('all', df), ('quarter ends', df[df.q]), ('other months', df[~df.q])):
    for per, sub in (('IS <=2021', g[g.d.dt.year <= 2021]), ('OOS 2022+', g[g.d.dt.year >= 2022])):
        print(f"  {name:13s} {per:9s} n {len(sub):3d}  {line(sub)}", flush=True)
