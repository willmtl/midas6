"""AAII bull-bear spread as a contrarian signal (video n4sIKJ_sNfs). Data: weekly AAII survey 1987-07 .. 2024-06-27, CSV from
github psinopoli/AAII-Sentiment (AAII's own file is behind a login), cached as engine/.cache/aaii/AAII_20240627.csv; checked
against AAII's records (bear 0.70 on 2009-03-05, bull 0.66 on 1987-08-21). The survey is dated Thursday and published that day,
so the signal enters at the next session's close. Forward SPY return over 4/13/26 weeks (20/65/130 sessions), mean, median, hit rate,
per era, vs all weeks. Control: weeks with SPY >= 10% below its 252d high (sentiment is mostly a drawdown proxy?)."""
import numpy as np
import pandas as pd
from engine import data

a = pd.read_csv('engine/.cache/aaii/AAII_20240627.csv')
a = a[a.Date.str[0].str.isdigit()].astype({'Bullish': float, 'Bearish': float})
a['d'] = pd.to_datetime(a.Date, format='%m-%d-%y')
a['sp'] = a.Bullish.astype(float) - a.Bearish.astype(float)
a = a.set_index('d').sort_index()
c = data.bars('SPY', '1993-01-01')['adj_close']
dd = c / c.rolling(252, min_periods=60).max() - 1
H = {'4w': 20, '13w': 65, '26w': 130}
rows = []
for d, sp in a.sp.items():
    i = c.index.searchsorted(d + pd.Timedelta(days=1))
    if i + 130 >= len(c) or d < c.index[0]:
        continue
    r = {'d': d, 'sp': sp, 'bear': a.Bearish[d], 'dd': dd.iloc[i]}
    for k, h in H.items():
        r[k] = c.iloc[i + h] / c.iloc[i] - 1
    rows.append(r)
e = pd.DataFrame(rows).set_index('d')
e['z'] = (e.sp - e.sp.rolling(52, min_periods=26).mean()) / e.sp.rolling(52, min_periods=26).std()  # real-time anomaly
ERAS = {'93-99': ('1993', '1999'), '00-13': ('2000', '2013'), '14-19': ('2014', '2019'), '20-24': ('2020', '2024')}
G = {
    'all weeks': e.sp > -9,
    'spread <= -20': e.sp <= -0.20,
    'bearish >= 50%': e.bear >= 0.50,
    'z <= -1.5 (52w)': e.z <= -1.5,
    'spread >= +30': e.sp >= 0.30,
    'dd <= -10% (control)': e.dd <= -0.10,
    'spread <= -20 & dd > -10%': (e.sp <= -0.20) & (e.dd > -0.10),
    'dd <= -10% & spread > -20': (e.dd <= -0.10) & (e.sp > -0.20),
}
out = []
for era, (s, t) in [('all', ('1993', '2024'))] + list(ERAS.items()):
    x = e.loc[s:t]
    out.append(era)
    for g, m in G.items():
        y = x[m.loc[s:t]]
        cells = ' | '.join(f'{k} {y[k].mean()*100:+5.2f}/{y[k].median()*100:+5.2f}/{(y[k] > 0).mean()*100:3.0f}%' for k in H)
        out.append(f'  {g:28s} n {len(y):4d}  {cells}')
# isolate big wins: top-5 13w outcomes removed from spread <= -20
y = e[e.sp <= -0.20]['13w']
out.append(f'spread <= -20 13w mean without its 5 best weeks: {y.drop(y.nlargest(5).index).mean()*100:+.2f}% (with {y.mean()*100:+.2f}%)')
out.append('signal weeks spread <= -20 by year: ' + ', '.join(f'{k}:{v}' for k, v in e[e.sp <= -0.20].index.year.value_counts().sort_index().items()))
txt = 'AAII bull-bear spread vs forward SPY (cells: mean/median/hit%)\n' + '\n'.join(out)
print(txt)
open('engine/reports/aaii_sentiment.txt', 'w').write(txt + '\n')
