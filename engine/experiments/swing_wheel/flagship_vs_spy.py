# User ask (2026-12-23): is flagship's Oct-Dec 2026 loss because SPY is down? Flagship monthly return vs SPY month / SPY 200d.
import pandas as pd, yfinance as yf
f = pd.read_csv('engine/.cache/flagship_daily.csv', index_col=0, parse_dates=True).iloc[:, 0]
f = f[(f.index >= '2016-09') & (f.index <= '2026-12-01')]   # bad 2026-12-31 row
spy = yf.download('SPY', start='2015-01-01', auto_adjust=True, progress=False)['Close'].squeeze()
fm = (1 + f).groupby(f.index.to_period('M')).prod() - 1
sm = spy.groupby(spy.index.to_period('M')).last().pct_change()
above = (spy > spy.rolling(200).mean()).groupby(spy.index.to_period('M')).first()   # regime at month start
D = pd.DataFrame({'flag': fm, 'spy': sm, 'above200': above}).dropna()
print('corr monthly', round(D.flag.corr(D.spy), 2), '| daily', round(f.corr(spy.pct_change().reindex(f.index)), 2))
D['spy_mo'] = pd.cut(D.spy, [-1, -.03, 0, .03, 1], labels=['<-3%', '-3..0', '0..3%', '>3%'])
for k in ('spy_mo', 'above200'):
    g = D.groupby(k, observed=True).flag
    print(pd.DataFrame({'n': g.size(), 'mean%': g.mean() * 100, 'median%': g.median() * 100, 'win%': g.apply(lambda x: (x > 0).mean() * 100)}).round(1))
print((D.loc['2025-06':, ['flag', 'spy']] * 100).round(1).assign(above200=D.above200).to_string())
