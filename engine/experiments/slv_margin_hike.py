# SLV after CME silver margin hikes (List 6 #4). CME notices are 403 to scripts, so the event list is the hikes with an exact
# announcement date found in news (web search 2026-12-23); effective = next session unless stated. Partial test only.
# Event: SLV adj close on the announcement day -> close h sessions later. Control: every other day whose prior 5-day SLV
# return is within the same tercile of 5-day returns AND whose 20-day realized vol is within +-25% of the event's.
# Output: engine/reports/slv_margin_hike.txt
import numpy as np, pandas as pd
import engine.data as D
EV = ['2021-02-01', '2025-12-11', '2025-12-26', '2025-12-30', '2026-01-29', '2026-02-02', '2026-02-05', '2026-11-24']
c = D.bars('SLV', '2019-01-01').adj_close; r = c.pct_change()
p5, vol = c / c.shift(5) - 1, r.rolling(20).std() * 252 ** .5
q = pd.qcut(p5, 3, labels=False)
out = ['SLV after announced CME silver margin hikes (announcement-day close -> close h sessions later, %); control = same 5d-return tercile, 20d vol +-25%']
ev = [c.index[c.index >= pd.Timestamp(d)][0] for d in EV]
for h in (1, 5, 10):
    f = (c.shift(-h) / c - 1) * 100; rows = []
    for d in ev:
        if pd.isna(f[d]): continue
        m = (q == q[d]) & (vol.between(vol[d] * .75, vol[d] * 1.25)) & ~c.index.isin(ev); cf = f[m].dropna()
        rows.append((d.date(), f[d], cf.median(), (cf < f[d]).mean(), len(cf)))
    out.append(f'\nh {h}:')
    out += [f'  {d} p5 {p5[pd.Timestamp(d)]*100:+5.1f}% vol {vol[pd.Timestamp(d)]:.0%} | event {x:+6.2f} control median {m:+6.2f} event pct-rank {pr:.0%} (n ctrl {n})' for d, x, m, pr, n in rows]
    x = np.array([r_[1] - r_[2] for r_ in rows])
    out.append(f'  events {len(x)} excess mean {x.mean():+.2f} median {np.median(x):+.2f} neg {(x < 0).sum()}/{len(x)}')
print('\n'.join(out)); open('engine/reports/slv_margin_hike.txt', 'w').write('\n'.join(out) + '\n')
