"""BTC cash-and-carry: long spot, short CME futures (both tradable at IBKR). Proxy: spot minus BITO (front-month CME futures
ETF, 2021-10+; it earns T-bills on its collateral and charges 0.95%/yr), so excess = spot - BITO - 0.95%/yr fee.
Spot: Yahoo BTC-USD (00:00 UTC close, ~4h after the 16:00 ET ETF close: noise, not bias) to 2023; IBIT (same close) 2024+.
Costs: 0.5%/yr roll drag assumed. Stack = A+3D take 4x, wait; bills = BIL. yfinance auto_adjust (total return)."""
import numpy as np, pandas as pd, yfinance as yf
px = yf.download(['BTC-USD', 'BITO', 'IBIT', 'BIL'], start='2021-10-15', progress=False, auto_adjust=True)['Close']
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
ret = px.pct_change(); bito = ret['BITO'].dropna(); f = ret['BIL'].reindex(bito.index).fillna(0)
spot = ret['BTC-USD'].reindex(bito.index).where(bito.index < '2024-01-12', ret['IBIT'].reindex(bito.index))
p = (spot - bito - (.0095 + .005) / 252).dropna()
sh = lambda x: x.mean() / x.std() * 252 ** .5
for name, a, b in (('all', None, None), ('IS 2021-23', None, '2023'), ('OOS 2024+', '2024', None)):
    x = p[a:b]; print(f"{name}: ex {x.mean()*252*100:6.2f}%/yr, vol {x.std()*252**.5*100:5.2f}%, Sharpe {sh(x):5.2f}")
m = p.resample('ME').sum(); print("monthly: Sharpe", round(m.mean() / m.std() * 12 ** .5, 2), "worst", round(m.min() * 100, 2), "best 3 share of total", round(m.nlargest(3).sum() / m.sum(), 2))
print("by year %:", (p.groupby(p.index.year).sum() * 100).round(2).to_dict())
r = E.pct_change().reindex(p.index).fillna(0); fr = f.reindex(p.index).fillna(0)
print("corr to stack", round(p.corr(r), 2))
for k in (.5, 1, 2, 4):
    y = r + k * p; e = y - fr
    print(f"stack + {k}x: ex Sharpe all {sh(e):.2f}, IS {sh(e[:'2023']):.2f}, OOS {sh(e['2024':]):.2f}; maxDD {((1+y).cumprod()/(1+y).cumprod().cummax()-1).min()*100:.2f}%")
e = r - fr; print(f"stack same window: ex {sh(e):.2f}, IS {sh(e[:'2023']):.2f}, OOS {sh(e['2024':]):.2f}")
