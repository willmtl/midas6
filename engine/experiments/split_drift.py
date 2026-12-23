"""Post-split drift (video KayNeFqZoAo: "1,968 US forward splits 2000-2025: the drift has disappeared"; Ikenberry et al. 1996
found ~+8% excess in year 1). Cache only: Polygon splits (engine/.cache/splits, latest file per ticker) x cached daily bars
(engine/.cache/bars). Forward splits with ratio >= 1.5, ex-date 2000+, price >= $5 the day before. Entry at the ex-date close (the
announcement is earlier, so this is the tradable post-split drift). Excess vs SPY over 20/60/250 sessions. Baseline: the same
tickers' month-end entries (same pool, so survivorship hits both). Per era, mean/median/hit, t on the mean."""
import glob
import os
import numpy as np
import pandas as pd

latest = {}
for p in sorted(glob.glob('engine/.cache/splits/*.parquet')):
    latest[p.split('/')[-1].rsplit('_', 1)[0]] = p
bars = {}   # largest cached file per ticker (longest history); empty files skipped
for p in glob.glob('engine/.cache/bars/*.parquet'):
    tk, n = p.split('/')[-1].split('_')[0], os.path.getsize(p)
    if tk in latest | {'SPY': 0} and n > bars.get(tk, ('', 0))[1]:
        bars[tk] = (p, n)
spy = pd.read_parquet(bars.pop('SPY')[0])['adj_close']
H = (20, 60, 250)
ev, base = [], []
for tk, (p, _) in bars.items():
    b = pd.read_parquet(p)
    c, raw = b['adj_close'].dropna(), b['close']
    c = c[~c.index.duplicated()]
    if len(c) < 300:
        continue
    s = pd.read_parquet(latest[tk])
    s = s[(s.split_to / s.split_from >= 1.5)]
    sp = spy.reindex(c.index).ffill()
    def fwd(i):
        return [c.iloc[i + h] / c.iloc[i] - sp.iloc[i + h] / sp.iloc[i] if i + h < len(c) else np.nan for h in H]
    for d in pd.to_datetime(s.execution_date):
        i = c.index.searchsorted(d)
        if d.year < 2000 or i < 1 or i >= len(c) or (c.index[i] - d).days > 4 or raw.iloc[i - 1] < 5:
            continue
        ev.append([tk, c.index[i], *fwd(i)])
    me = c.index.to_series().groupby(c.index.to_period('M')).last()
    for d in me[me >= '2000-01-01']:
        i = c.index.get_loc(d)
        if raw.iloc[i] >= 5:
            base.append([tk, d, *fwd(i)])
cols = ['tk', 'd'] + [f'{h}d' for h in H]
ev, base = (pd.DataFrame(x, columns=cols).set_index('d').sort_index() for x in (ev, base))
ERAS = {'all': ('2000', '2026'), '00-13': ('2000', '2013'), '14-19': ('2014', '2019'), '20-23': ('2020', '2023'), '24+': ('2024', '2026')}
out = [f'forward splits >= 1.5:1, ex-date entry, excess vs SPY in %: mean / median / hit / t; {ev.tk.nunique()} tickers']
for era, (a, z) in ERAS.items():
    out.append(era)
    for nm, x in (('splits', ev.loc[a:z]), ('baseline', base.loc[a:z])):
        cells = []
        for h in H:
            y = x[f'{h}d'].dropna() * 100
            cells.append(f'{h}d {y.mean():+6.2f}/{y.median():+6.2f}/{(y > 0).mean()*100:3.0f}% t{y.mean() / y.std() * np.sqrt(len(y)):+5.1f}')
        out.append(f'  {nm:9s} n {len(x):6d}  ' + ' | '.join(cells))
y = ev['250d'].dropna()
out.append(f'splits 250d mean without top 10 events: {y.drop(y.nlargest(10).index).mean()*100:+.2f}% (with {y.mean()*100:+.2f}%)')
txt = '\n'.join(out)
print(txt)
open('engine/reports/split_drift.txt', 'w').write(txt + '\n')
