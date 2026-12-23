# List 11 #2: NUE/STLD on the finished-steel vs scrap margin. CME HRC / busheling scrap futures history is not in the
# repo (CME DataMine is paid), so the margin is proxied by BLS PPI from FRED: WPU1017 (steel mill products) minus
# WPU1012 (iron and steel scrap), log levels, 3-month change. Monthly; a month's PPI is used from the first session on or
# after the 20th of the next month (release lag; shortcut: fixed day, not the real release dates). Hold 21 sessions,
# equal-weight NUE + STLD (adjusted closes). Margin widening (3m change in the top third of earlier months, past only)
# -> long; compressing (bottom third) -> short. Control: the same rule on steel PPI alone. Shares first; options only if
# it holds IS 2020-23 and OOS 2024+ and not top-event driven.
# Output: engine/reports/steel_scrap.txt
import numpy as np, pandas as pd
import engine.data as D
m = lambda s: D.fred(s).resample('MS').last()
st, sc = np.log(m('WPU1017')), np.log(m('WPU1012'))
X = pd.DataFrame({'margin': (st - sc).diff(3), 'steel': st.diff(3)}).dropna()
px = pd.concat([D.bars(t)['adj_close'] for t in ('NUE', 'STLD')], axis=1).dropna()
px.index = pd.to_datetime(px.index).tz_localize(None).normalize()
ret = (px.shift(-21) / px - 1).mean(1)
rows = []
for d, x in X.iterrows():
    avail = d + pd.DateOffset(months=1, days=19)
    i = px.index.searchsorted(avail)
    if avail < px.index[0] or i >= len(px) - 21: continue   # no bars yet (NUE/STLD bars start 2019)
    rows.append(dict(m=d, d=px.index[i], r=ret.iloc[i], **x))
R = pd.DataFrame(rows).set_index('m')
for c in ('margin', 'steel'):
    R[c + '_t'] = [np.nan if len(X[c][:R.index[i]]) < 37 else (1 if R[c].iloc[i] >= X[c][:R.index[i]].iloc[:-1].quantile(2 / 3) else -1 if R[c].iloc[i] <= X[c][:R.index[i]].iloc[:-1].quantile(1 / 3) else 0)
                   for i in range(len(R))]
out = [f'months {len(R)} ({R.d.min():%Y-%m}..{R.d.max():%Y-%m}); 21-session NUE+STLD return after availability; all-month median {R.r.median():+.2%}']
for c in ('margin', 'steel'):
    out.append(f'\n{c} rule (long top third, short bottom third of 3m change, past-only terciles)')
    for nm, a, b in (('2019', '2019', '2019'), ('IS 2020-23', '2020', '2023'), ('OOS 2024+', '2024', '2030')):
        g = R[a:b].dropna(subset=[c + '_t']); p = (g[c + '_t'] * g.r)[g[c + '_t'] != 0] * 100
        if not len(p): continue
        top = p.abs().nlargest(max(1, len(p) // 10)).index
        out.append(f'  {nm:10s} trades {len(p):3d} sum {p.sum():+7.2f}pt median {p.median():+.2f} win {(p > 0).mean():.0%} | ex-top10% |x| {p.drop(top).sum():+7.2f} | '
                   f'long n {(g[c + "_t"] == 1).sum()} median r {g.r[g[c + "_t"] == 1].median():+.2%}, short n {(g[c + "_t"] == -1).sum()} median r {g.r[g[c + "_t"] == -1].median():+.2%} | '
                   f'rank corr({c}, r) {g[c].rank().corr(g.r.rank()):+.2f}')
print('\n'.join(out)); open('engine/reports/steel_scrap.txt', 'w').write('\n'.join(out) + '\n')
