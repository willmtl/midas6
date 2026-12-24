# Merger break recovery (List 9 #7): targets after a deal termination is public. Target = filer of an 8-K with "definitive
# agreement to be acquired" in the prior 730 days that then files a termination 8-K. Entry: open of the session after the
# filing date (results public). Condition: break-day close below the pre-deal close (day before the deal 8-K) after SPY
# adjustment. Forward 5/21/63 sessions vs SPY; control: the same stocks' other 1-day drops of the same size bucket (no deal).
# Output: engine/reports/merger_break.txt
import sys, numpy as np, pandas as pd
from engine.experiments.list9.ev import filings, dedupe, bars, spy, fwd, tails
T = dedupe(filings('"mutually agreed to terminate the merger agreement"', '"terminated the merger agreement"',
                   '"termination of the merger agreement"', '"terminate the merger agreement"'), 60)
A = filings('"definitive agreement to be acquired"')
print('termination filings (deduped)', len(T), 'deal filings', len(A), flush=True)
rows, ctl = [], []
for tk, g in T.groupby('ticker'):
    a = A[A.ticker == tk]
    if not len(a): continue
    b = bars(tk)
    if b is None: continue
    s = spy()
    for d in g.filed:
        pa = a[(a.filed < d) & (a.filed >= d - pd.Timedelta(days=730))]
        if not len(pa): continue
        d0 = pa.filed.iloc[0]
        i_pre, i_brk = b.index.searchsorted(d0) - 1, b.index.searchsorted(d)
        if i_pre < 1 or i_brk + 1 >= len(b) or b.index[i_brk] - d > pd.Timedelta(days=4): continue
        pre, brk = b.close.iloc[i_pre], b.close.iloc[i_brk]
        sp = s.close.asof(b.index[i_brk]) / s.close.asof(b.index[i_pre])
        day = b.close.iloc[i_brk] / b.close.iloc[i_brk - 1] - 1
        rows.append(dict(t=tk, d=b.index[i_brk], deal=d0, rel_pre=brk / (pre * sp) - 1, day=day, px=brk,
                         **{f'f{h}': fwd(b, i_brk + 1, h) for h in (5, 21, 63)}))
    # control: other 1-day drops <= -8% outside +-250 sessions of any deal / termination filing for this ticker
    r = b.close.pct_change(); bad = set()
    for d in list(a.filed) + list(g.filed):
        k = b.index.searchsorted(d); bad |= set(range(k - 250, k + 250))
    for i in np.where(r.values <= -0.08)[0]:
        if i in bad or i + 64 >= len(b): continue
        ctl.append(dict(t=tk, d=b.index[i], day=r.iloc[i], **{f'f{h}': fwd(b, i + 1, h) for h in (5, 21, 63)}))
R, C = pd.DataFrame(rows), pd.DataFrame(ctl)
R = R[R.px >= 3]; C = C[C.t.isin(R.t)]
R.to_csv('engine/reports/merger_break_rows.csv', index=False)
out = [f'breaks with a prior deal 8-K: {len(R)} ({R.t.nunique()} tickers); below SPY-adjusted pre-deal price {(R.rel_pre < 0).sum()}; '
       f'controls (same tickers, -8% days away from deals) {len(C)}']
for name, X in (('all breaks', R), ('below pre-deal', R[R.rel_pre < 0]), ('below pre-deal, break day <= -8%', R[(R.rel_pre < 0) & (R.day <= -.08)])):
    out.append(f'\n== {name}')
    for h in (5, 21, 63):
        out.append('  ' + tails(X[f'f{h}'], f'{h:2d}d all'))
        out.append('  ' + tails(X[X.d < '2024'][f'f{h}'], f'{h:2d}d IS ') + ' || ' + tails(X[X.d >= '2024'][f'f{h}'], 'OOS'))
out.append('\n== control: same-size drops, no deal')
for h in (5, 21, 63): out.append('  ' + tails(C[f'f{h}'], f'{h:2d}d'))
print('\n'.join(out)); open('engine/reports/merger_break.txt', 'w').write('\n'.join(out) + '\n')
