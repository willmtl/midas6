# Sharpe 4 brute force: FX carry with currency ETFs (FXE/FXY/FXF/FXB/FXA/FXC) + USD bills; signal = the ETF's trailing 12-month
# interest distributions / price (its foreign deposit rate net of fee; FRED interbank series timed out 2026-12-23) minus rf. Long the top-2 carry currencies, short the bottom-2 (USD counts as a 7th leg at 0
# carry when it ranks), monthly rebalance, 10 bp/side, borrow 1%/yr. ETF total returns already include the deposit interest.
import numpy as np, pandas as pd
import engine.data as D
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
CC = {'FXE': 'EZ', 'FXY': 'JP', 'FXF': 'CH', 'FXB': 'GB', 'FXA': 'AU', 'FXC': 'CA'}
A = pd.DataFrame({tk: tr(tk) for tk in CC}); A = A[~A.index.duplicated()].sort_index()
def yld(tk):
    b = px_(tk); dv = D.dividends(tk); dv = dv.groupby(pd.to_datetime(dv.ex_dividend_date)).cash_amount.sum()
    return dv.reindex(b.index).fillna(0).rolling(252).sum() / b.close
px_ = lambda tk: (lambda b: b[~b.index.duplicated()])(px(tk))
rate = pd.DataFrame({tk: yld(tk) for tk in CC})
rate = rate[~rate.index.duplicated()]
carry = rate.resample('ME').last().sub((rf * 252).resample('ME').mean(), axis=0)          # month-end, known at the close
carry['USD'] = 0.0
f = rf.reindex(A.index).ffill().fillna(0); ex = A.sub(f, axis=0); ex['USD'] = 0.0
rk = carry.rank(1); n = carry.notna().sum(1)
W = (rk > n.values[:, None] - 2).astype(float) / 2 - (rk <= 2).astype(float) / 2
w = W.reindex(A.index.to_period('M').to_timestamp('M')).set_axis(A.index).fillna(0)
p = (w.shift() * ex).sum(1) - .001 * w.diff().abs().sum(1) - .01 / 252 * w.clip(upper=0).abs().sum(1)
p = p[p.ne(0).cummax()]
sh = lambda x: x.mean() / x.std() * 252 ** .5
r = E.pct_change().dropna(); ix = r.index.intersection(p.index); q = p[ix]
print(f"FX carry {p.index[0]:%Y-%m} to {p.index[-1]:%Y-%m}: ex Sharpe all {sh(p):.2f}, to 2019 {sh(p[:'2019']):.2f}, IS {sh(p['2020':'2023']):.2f}, OOS {sh(p['2024':]):.2f}; vol {p.std()*252**.5*100:.1f}%; corr to stack {r[ix].corr(q):.2f}")
print("avg weights:", w.mean().round(2).to_dict())
for k in (.5, 1, 2):
    y = r[ix] + k * q; e = y - f.reindex(ix).fillna(0)
    print(f"  stack + {k}x: ex Sharpe all {sh(e):.2f}, IS {sh(e[:'2023']):.2f}, OOS {sh(e['2024':]):.2f}; raw {sh(y):.2f}")
print("median carry by ETF (%/yr):", (carry.median() * 100).round(2).to_dict())
