# Funding stress -> KRE put spread? Signal: SOFR above the Fed's reserve rate (IOER to 2021-07-28, IORB after) on >= 8 of
# the last 10 business days, counted only outside month-end windows (last 3 / first 2 business days of each month, which
# hold every quarter-end). SOFR for day t prints t+1 08:00 ET: act at the t+1 close. Underlying first: KRE forward 21-day
# return and its residual over beta x QQQ, signal days vs the rest, IS 2018-23 / OOS 2024+, per episode (not per day).
# FRED CSVs downloaded to engine/.cache/fred/{SOFR,IORB,IOER}.csv (fred.stlouisfed.org times out from the stack).
# Output: engine/reports/sofr_iorb_kre.txt
import numpy as np, pandas as pd
import engine.data as D
rd = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True).iloc[:, 0].pipe(pd.to_numeric, errors='coerce')
sofr = rd('SOFR').dropna(); pol = pd.concat([rd('IOER')[:'2021-07-28'], rd('IORB')['2021-07-29':]]).dropna()
k = D.bars('KRE', '2017-01-01').close; q = D.bars('QQQ', '2017-01-01').close
X = pd.DataFrame({'s': (sofr - pol.reindex(sofr.index, method='ffill')) * 100}).dropna()   # bp
m = X.index.to_period('M'); pos = X.groupby(m).cumcount(); rev = X.groupby(m).cumcount(ascending=False)
X['me'] = (pos < 2) | (rev < 3)
c = X.s[~X.me].gt(0).astype(float).rolling(10).sum()
X['sig'] = c.reindex(X.index).ffill() >= 8
X['sig'] = X.sig.shift(1).fillna(False).astype(bool)   # known next morning
lr = np.log(k).diff(); lq = np.log(q).diff()
beta = lr.rolling(252).cov(lq) / lq.rolling(252).var()
f21 = np.log(k).shift(-21) - np.log(k); q21 = np.log(q).shift(-21) - np.log(q)
X = X.join(pd.DataFrame({'k21': f21, 'q21': q21, 'b': beta}), how='inner').dropna()
X['res'] = X.k21 - X.b * X.q21
X['ep'] = (X.sig != X.sig.shift()).cumsum()
out = [f'days {len(X)} ({X.index[0].date()}..{X.index[-1].date()}), signal days {X.sig.sum()}, spread bp median {X.s.median():+.1f}']
for name, h in (('IS 2018-23', X[:'2023']), ('OOS 2024+', X['2024':])):
    for sg in (True, False):
        g = h[h.sig == sg]
        if not len(g): out.append(f'{name} sig={sg}: none'); continue
        ne = g.ep.nunique()
        out.append(f'{name} sig={sg:d} days {len(g):4d} episodes {ne:3d} | KRE 21d median {g.k21.median():+.2%} mean {g.k21.mean():+.2%} '
                   f'P(<-10%) {(g.k21 < -.10).mean():.1%} | resid vs QQQ median {g.res.median():+.2%} P(resid<-10%) {(g.res < -.10).mean():.1%} '
                   f'| QQQ 21d median {g.q21.median():+.2%}')
E = X[X.sig].groupby('ep').agg(start=('s', lambda s: s.index[0].date()), end=('s', lambda s: s.index[-1].date()), days=('s', 'size'),
                                 spread=('s', 'median'), k21=('k21', 'first'), res=('res', 'first'), q21=('q21', 'first'))
out.append('\nepisodes (KRE/QQQ 21d from the first signal day):\n' + E.to_string(float_format=lambda v: f'{v:+.3f}'))
w = X.nsmallest(15, 'res')
out.append('\n15 worst KRE 21d residual windows (start day, signal?):\n' + w[['s', 'sig', 'k21', 'q21', 'res']].to_string(float_format=lambda v: f'{v:+.3f}'))
print('\n'.join(out)); open('engine/reports/sofr_iorb_kre.txt', 'w').write('\n'.join(out) + '\n')
