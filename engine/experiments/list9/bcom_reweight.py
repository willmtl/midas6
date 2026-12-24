# Commodity index reweight (List 9 #10). BCOM target vs pre-implementation weights are not free (blocked), so the proxy:
# the January reweight (BCOM rolls to new target weights over business days 6-10 of January) sells the components that
# rose most the year before (price drift lifted their weight above target) and buys the laggards. Commodity ETFs as
# components; prior-year return (Dec-31 to Dec-31) vs the equal-weight basket. Windows: pre (BD1-5, is it priced
# before?), roll (close BD5 -> close BD10), after (BD10 -> BD20). Relative to the basket. Output: bcom_reweight.txt
import numpy as np, pandas as pd
import engine.data as D
TK = ['GLD', 'SLV', 'USO', 'UNG', 'CORN', 'WEAT', 'SOYB', 'CPER', 'CANE', 'UGA', 'BNO']
def adj(t):
    b = D.bars(t, start='2012-01-01')
    for _, s in D.splits(t).iterrows():   # reverse splits missing from some ETF bars (UNG 2024): adjust where the jump shows
        k = b.index.searchsorted(pd.Timestamp(s.execution_date))
        if 0 < k < len(b) and abs(b.open.iloc[k] / b.close.iloc[k - 1] - 1) > .3: b.iloc[:k] *= s.split_from / s.split_to
    return b.close
C = pd.concat({t: adj(t) for t in TK}, axis=1)
rows = []
for y in range(2013, 2027):
    jan = C.index[(C.index.year == y) & (C.index.month == 1)]
    dec = C.index[C.index < f'{y}-01-01']
    if len(jan) < 20 or not len(dec): continue
    p0, p5, p10, p20 = C.loc[dec[-1]], C.loc[jan[4]], C.loc[jan[9]], C.loc[jan[19]]
    prev = C.loc[dec[-1]] / C.asof(pd.Timestamp(f'{y - 1}-01-01') - pd.Timedelta(days=1)) - 1
    ok = prev.notna() & p20.notna() & p0.notna()
    if ok.sum() < 5: continue
    rel = lambda a, b: (b / a - 1)[ok] - (b / a - 1)[ok].mean()
    for t in ok[ok].index:
        rows.append(dict(y=y, t=t, prev=prev[t] - prev[ok].mean(), pre=rel(p0, p5)[t], roll=rel(p5, p10)[t], after=rel(p10, p20)[t]))
R = pd.DataFrame(rows); R['q'] = R.groupby('y').prev.transform(lambda x: pd.qcut(x.rank(method='first'), 3, labels=['loser', 'mid', 'winner']))
out = [f'{len(R)} component-years, {R.y.min()}..{R.y.max()}; relative to the equal-weight basket']
for w in ('pre', 'roll', 'after'):
    g = R.groupby('q', observed=True)[w]
    ls = R[R.q == 'winner'].groupby('y')[w].mean() - R[R.q == 'loser'].groupby('y')[w].mean()
    out.append(f'{w:5s} winner {g.median()["winner"]:+.2%} loser {g.median()["loser"]:+.2%} (medians) | winner-loser per year: '
               f'median {ls.median():+.2%} neg {(ls < 0).mean():.0%} IS {ls[ls.index < 2024].median():+.2%} OOS {ls[ls.index >= 2024].median():+.2%} | '
               + ' '.join(f'{y % 100:02d} {v:+.1%}' for y, v in ls.items()))
    out.append(f'      rank corr prev vs {w}: ' + ' '.join(f'{y % 100:02d} {g2.prev.rank().corr(g2[w].rank()):+.2f}' for y, g2 in R.groupby('y')))
print('\n'.join(out)); open('engine/reports/bcom_reweight.txt', 'w').write('\n'.join(out) + '\n')
