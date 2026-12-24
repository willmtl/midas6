# Retail inventories rising while sales weaken (first-published Census MTIS figures) -> XRT put spread? For every MTIS
# release (ALFRED vintages of RETAILIMSA / RETAILSMSA, release day found by bisecting vintage dates; curl-collected into
# engine/.cache/alfred/retail/<series>_<release>.csv, last 3 observations each) take month M's first print vs M-1 in the
# same vintage. Signals: combo = inventories up AND sales down; sales-only = sales down. Underlying first: XRT release-day
# open->close (MTIS is 10:00 ET), and close->+5/+21 sessions, raw and as residual over beta x SPY; IS 2013-23 / OOS 2024+.
# Output: engine/reports/retail_inv_xrt.txt
import glob, numpy as np, pandas as pd
import engine.data as D
def vint(s):
    out = {}
    for f in glob.glob(f'engine/.cache/alfred/retail/{s}_*.csv'):
        v = pd.read_csv(f, header=None, names=['m', 'v'], parse_dates=['m']).set_index('m').v
        out[pd.Timestamp(f.rsplit('_', 1)[1][:10])] = v
    return out
I, S = vint('RETAILIMSA'), vint('RETAILSMSA')
x = D.bars('XRT', '2012-01-01')[['open', 'close']].copy(); y = D.bars('SPY', '2012-01-01')
for d, v in (x.close / x.close.shift()).items():   # Polygon leaves XRT's 2015-09-11 2:1 split unadjusted: back-adjust split-sized jumps
    for f in (1 / 2, 1 / 3, 2, 3):
        if abs(v / f - 1) < .03: x.loc[:d - pd.Timedelta(days=1)] *= f
lx, ly = np.log(x.close).diff(), np.log(y.close).diff()
beta = (lx.rolling(252).cov(ly) / ly.rolling(252).var()).shift()
rows = []
for d, iv in sorted(I.items()):
    if d not in S or len(iv) < 2: continue
    m = iv.index[-1]; sv = S[d]
    if m not in sv.index or m - pd.DateOffset(months=1) not in sv.index: continue
    pm = m - pd.DateOffset(months=1)
    k = x.index.searchsorted(d)
    if k + 21 >= len(x): continue
    dd = x.index[k]
    f = lambda s, n: np.log(s.close.iloc[k + n] / s.close.iloc[k])
    b = beta.iloc[k]
    rows.append(dict(d=dd, m=m, dI=iv[m] / iv[pm] - 1, dS=sv[m] / sv[pm] - 1,
                     oc=np.log(x.close.iloc[k] / x.open.iloc[k]) - b * np.log(y.close.iloc[k] / y.open.iloc[k]),
                     x5=f(x, 5), x21=f(x, 21), r5=f(x, 5) - b * f(y, 5), r21=f(x, 21) - b * f(y, 21)))
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R['combo'] = (R.dI > 0) & (R.dS < 0); R['sales'] = R.dS < 0
out = [f'releases {len(R)} {R.d.min().date()}..{R.d.max().date()}; combo {R.combo.sum()}, sales-down {R.sales.sum()}']
for name, h in (('IS 2013-23', R[~R.oos]), ('OOS 2024+', R[R.oos])):
    out.append(f'\n{name} n {len(h)}')
    for lab, mm in (('combo inv up & sales down', h.combo), ('sales down (any inv)', h.sales), ('sales down & inv not up', h.sales & ~h.combo),
                    ('sales up', ~h.sales)):
        g = h[mm]
        if len(g) < 2: out.append(f'  {lab:28s} n {len(g)}'); continue
        out.append(f'  {lab:28s} n {len(g):3d} | release day resid open->close median {g.oc.median() * 1e4:+6.1f}bp | +5d XRT median {g.x5.median():+.2%} resid median {g.r5.median():+.2%} '
                   f'| +21d XRT median {g.x21.median():+.2%} P(<-5%) {(g.x21 < -.05).mean():.0%} resid median {g.r21.median():+.2%} mean {g.r21.mean():+.2%} P(resid<-5%) {(g.r21 < -.05).mean():.0%}')
out.append('\ncombo events (worst +21d resid first):\n' + R[R.combo].sort_values('r21')[['d', 'm', 'dI', 'dS', 'oc', 'x21', 'r21']].to_string(index=False, float_format=lambda v: f'{v:+.4f}'))
print('\n'.join(out)); open('engine/reports/retail_inv_xrt.txt', 'w').write('\n'.join(out) + '\n')
