# XHB when the 30y mortgage rate (Freddie Mac PMMS, weekly, FRED MORTGAGE30US, published Thursday noon) moves apart from
# the 10y Treasury yield (DGS10). Signal: 4-week change of the spread PMMS - DGS10 (10y on the PMMS date).
# Entry at the close of the first session after the PMMS date (conservative); XHB minus beta x SPY over 5/20 sessions.
# Output: engine/reports/xhb_mortgage_spread.txt
import io, urllib.request, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l4.common import line
get = lambda s: pd.read_csv(io.BytesIO(urllib.request.urlopen(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}', timeout=60).read()),
                            parse_dates=[0], index_col=0, na_values='.').iloc[:, 0].dropna()
m, y = get('MORTGAGE30US'), get('DGS10')
w = pd.DataFrame({'m': m, 'y': y.reindex(m.index, method='ffill')})['2007':]
w['sp'] = w.m - w.y; w['dsp'] = w.sp.diff(4); w['dm'] = w.m.diff(4); w['dy'] = w.y.diff(4)
X, S = D.bars('XHB', '2006-06-01').close, D.bars('SPY', '2006-06-01').close
rx, rs = X.pct_change(), S.pct_change()
beta = rx.rolling(250).cov(rs) / rs.rolling(250).var()
cal = X.index
out = [f'weeks {len(w)}, spread mean {w.sp.mean():.2f} pp, 4w change sd {w.dsp.std():.2f} pp']
rows = []
for d, x in w.dropna().iterrows():
    i = cal.searchsorted(d, 'right')
    if i + 20 >= len(cal): continue
    b = beta.iloc[i]
    for h in (5, 20):
        ex = (X.iloc[i + h] / X.iloc[i] - 1) - b * (S.iloc[i + h] / S.iloc[i] - 1)
        rows.append(dict(d=d, h=h, dsp=x.dsp, dm=x.dm, dy=x.dy, ex=ex * 1e4))
R = pd.DataFrame(rows)
for h in (5, 20):
    g = R[R.h == h].set_index('d')
    q = g.dsp.rank(pct=True)
    out.append(f'\n== horizon {h} sessions, XHB - beta x SPY, bp (weekly events overlap at h=20)')
    out.append(line('all weeks', g.ex))
    out.append(line('spread 4w change top 20% (widen)', g.ex[q > .8]))
    out.append(line('spread 4w change bottom 20%', g.ex[q < .2]))
    out.append(line('mortgage up, 10y flat/down', g.ex[(g.dm > .1) & (g.dy <= 0)]))
    out.append(line('mortgage down, 10y flat/up', g.ex[(g.dm < -.1) & (g.dy >= 0)]))
    out.append(f'  corr(dsp, ex) all {g.dsp.corr(g.ex):+.3f} pre20 {g[:"2019"].dsp.corr(g[:"2019"].ex):+.3f} '
               f'IS {g["2020":"2023"].dsp.corr(g["2020":"2023"].ex):+.3f} OOS {g["2024":].dsp.corr(g["2024":].ex):+.3f}')
print('\n'.join(out)); open('engine/reports/xhb_mortgage_spread.txt', 'w').write('\n'.join(out) + '\n')
