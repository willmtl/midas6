# ISM manufacturing new orders vs inventories (list 8 #6). Release = first session of the following month, 10:00 ET.
# Signal: change in (new orders - inventories) vs the previous month; compare with the change in headline PMI and with
# holding XLI on every release. Entry XLI 10:05 bar open (after the release; Polygon 5m), exit at the close of the
# release day and h = 5 / 20 sessions later (adjusted closes, entry rescaled by the same-day adj factor). Also XLI - SPY.
# Data: DBnomics ISM (current values, not first prints: seasonal factors are revised each January), 2021-01..2025-12 for
# the sub-indexes; that is all DBnomics has. Underlying first: options only if it holds IS 2021-23 and OOS 2024+.
# Output: engine/reports/ism_orders_inventories.txt
rk = lambda a, b: a.rank().corr(b.rank())   # Spearman without scipy
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments._list8 import ism
no, inv, pmi = ism('neword'), ism('inventories'), ism('pmi', 'pm')
CAL = D.bars('QQQ').index
px = {t: D.bars(t, start='2020-06-01') for t in ('XLI', 'SPY')}
rows = []
for p in no.index.intersection(inv.index):
    rel = CAL[CAL >= (p + 1).to_timestamp()]
    if not len(rel) or p - 1 not in no.index: continue
    d = rel[0]; k = CAL.get_loc(d)
    r = dict(p=str(p), d=d, ni=(no[p] - inv[p]) - (no[p - 1] - inv[p - 1]), dp=pmi.get(p, np.nan) - pmi.get(p - 1, np.nan))
    for t in ('XLI', 'SPY'):
        b = D.bars_5m(t, str(d.date()))
        a = px[t]; f = a.adj_close[d] / a.close[d]   # raw -> adjusted on the release day
        e = b.open[b.index.time >= pd.Timestamp('10:05').time()].iloc[0] * f
        for h in (0, 5, 20):
            if k + h < len(CAL) and CAL[k + h] in a.index: r[f'{t}{h}'] = a.adj_close[CAL[k + h]] / e - 1
    rows.append(r)
R = pd.DataFrame(rows).dropna(subset=['XLI0'])
for h in (0, 5, 20): R[f'rel{h}'] = R[f'XLI{h}'] - R[f'SPY{h}']
R.to_csv('engine/reports/ism_orders_inventories_rows.csv', index=False)
out = [f'{len(R)} releases {R.p.iloc[0]}..{R.p.iloc[-1]}; returns in % from the 10:05 open; IS 2021-23 / OOS 2024+',
       f'corr(new orders - inventories change, PMI change) {R.ni.corr(R.dp):+.2f}']
def show(name, g, sign=1):
    for h in (0, 5, 20):
        for c in ('XLI', 'rel'):
            v = sign * g[f'{c}{h}'].dropna() * 100
            if not len(v): continue
            i, o = v[g.d < '2024'], v[g.d >= '2024']
            out.append(f'{name:30s} {c:3s} h{h:2d} n{len(v):2d} med {v.median():+.2f} sum {v.sum():+6.1f} win {(v > 0).mean():.0%} | '
                       f'IS n{len(i)} sum {i.sum():+5.1f} med {i.median():+.2f} | OOS n{len(o)} sum {o.sum():+5.1f} med {o.median():+.2f} | '
                       f'ex-best sum {v.sum() - v.max():+.1f}')
show('all releases, long', R)
for col, nm in (('ni', 'NO-INV'), ('dp', 'PMI')):
    show(f'{nm} up (top third), long', R[R[col] >= R[col].quantile(2 / 3)])
    show(f'{nm} down (bottom third), long', R[R[col] <= R[col].quantile(1 / 3)])
    for h in (0, 5, 20):
        out.append(f'  sign({nm} change) x XLI h{h}: sum {(np.sign(R[col]) * R[f"XLI{h}"]).sum() * 100:+.1f}  '
                   f"  rank corr {rk(R[col], R[f"XLI{h}"]):+.2f} (IS {rk(R[R.d < "2024"][col], R[R.d < "2024"][f"XLI{h}"]):+.2f}, '
                   f'OOS {rk(R[R.d >= "2024"][col], R[R.d >= "2024"][f"XLI{h}"]):+.2f})')
print('\n'.join(out)); open('engine/reports/ism_orders_inventories.txt', 'w').write('\n'.join(out) + '\n')
