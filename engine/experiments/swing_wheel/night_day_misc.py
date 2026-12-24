"""Untested free-data legs: (1) overnight vs intraday split for GLD / TLT / SLV / USO / EEM / EFA (close->open vs open->close),
1 bp a side per leg per day; (2) BTC-USD day-of-week (weekend vs weekday hold). Excess over bills; stack 2019+."""
import numpy as np, pandas as pd, yfinance as yf
A = ['GLD', 'TLT', 'SLV', 'USO', 'EEM', 'EFA', 'HYG', 'XLU']
D = yf.download(A + ['BIL'], start='2010-01-01', progress=False, auto_adjust=True)
O, C = D['Open'], D['Close']; f = C['BIL'].pct_change()
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
st = E - f.reindex(E.index).fillna(0)
sh = lambda x: x.mean() / x.std() * 252 ** .5
row = lambda z: f"2010+ {sh(z):5.2f} pre20 {sh(z[:'2019']):5.2f} IS {sh(z['2020':'2023']):5.2f} OOS {sh(z['2024':]):5.2f} %/yr {z.mean()*252*100:6.2f}"
for a in A:
    on = (O[a] / C[a].shift() - 1 - 2e-4 - f).dropna(); day = (C[a] / O[a] - 1 - 2e-4).dropna()   # night leg funded at bills
    s = on.reindex(st.index).fillna(0)
    print(f"{a} night {row(on)} corr {s.corr(st):5.2f} stack+1x OOS {sh((st+s)['2024':]):.2f} | day {row(day)}")
b = yf.download('BTC-USD', start='2015-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change().dropna()
for n, m in (('Sat+Sun', b.index.dayofweek >= 5), ('Mon-Fri', b.index.dayofweek < 5)):
    z = b[m]; print(f"BTC {n}: ann Sharpe {z.mean() / z.std() * 365 ** .5:.2f} pre20 {z[:'2019'].mean() / z[:'2019'].std() * 365 ** .5:.2f} OOS {z['2024':].mean() / z['2024':].std() * 365 ** .5:.2f}")
