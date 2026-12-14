"""Forward returns by distance from the high (since 2019) x 20d realized-vol rank (in the past 252 sessions)."""
import numpy as np, pandas as pd
from engine.data import bars
T = ('SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
rows = []
for tk in T:
    p = bars(tk)['adj_close']
    dd = p / p.cummax() - 1
    rk = p.pct_change().rolling(20).std().rolling(252, 60).rank(pct=True)
    f = pd.DataFrame({'tk': tk, 'dd': pd.cut(dd, [-1, -0.15, -0.05, 0.01], labels=['>15% off', '5-15% off', '<5% off']),
                      'vol': pd.cut(rk, [0, 0.3, 0.7, 1], labels=['low', 'mid', 'high']),
                      'f20': p.shift(-20) / p - 1, 'f60': p.shift(-60) / p - 1})['2020-03':].dropna()
    rows.append(f)
df = pd.concat(rows)
g = lambda d: d.groupby(['dd', 'vol'], observed=True).agg(days=('f20', 'size'), f20=('f20', 'mean'), up20=('f20', lambda x: (x > 0).mean()),
                                                          f60=('f60', 'mean'), up60=('f60', lambda x: (x > 0).mean()))
print('ALL 9 (pooled)\n', g(df).round(3).to_string())
print('QQQ\n', g(df[df.tk == 'QQQ']).round(3).to_string())
print('unconditional f20 %.3f f60 %.3f' % (df.f20.mean(), df.f60.mean()))
