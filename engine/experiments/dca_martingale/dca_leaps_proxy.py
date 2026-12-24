# Proxy for the LEAPS dip rule (no option chains here): shares of mega caps bought on the first close -30% below the 252d high,
# held 252 sessions (1y LEAPS horizon). One shot vs DCA / martingale on further falls. Return on the full budget.
import numpy as np, pandas as pd, yfinance as yf
N = ['AAPL','MSFT','AMZN','GOOGL','META','TSLA','NVDA','BRK-B','AVGO','LLY','V','JPM','TSM','ORCL','NFLX']   # names that were top-10/15 by cap 2020-26 (not point-in-time)
px = yf.download(N, start='2004-01-01', auto_adjust=True, progress=False)['Close']
def trades(start):
    out = []
    for t in N:
        c = px[t].dropna(); dd = (c / c.rolling(252, min_periods=120).max() - 1).values; v = c.values; i = 252
        while i < len(c) - 1:
            if c.index[i] >= pd.Timestamp(start) and dd[i] <= -.30 and dd[i - 1] > -.30:
                out.append((t, i, v)); i += 252; continue
            i += 1
    return out
def run(T, steps, units, H=252):
    R = []
    for t, i, v in T:
        e = v[i]; end = min(i + H, len(v) - 1); q, cost, k = [units[0]], [e * units[0]], 1
        for j in range(i + 1, end + 1):
            while k < len(steps) and v[j] <= e * (1 + steps[k]): q.append(units[k]); cost.append(v[j] * units[k]); k += 1
        R.append((v[end] * sum(q) - sum(cost)) / (e * sum(units)))
    return np.array(R)
CFG = {'one shot at -30% (LEAPS rule)': ([0], [1]), 'split: half at -30%, half at a further -21% (= -45% off high)': ([0, -.214], [1, 1]),
       'DCA 3 equal: -30% / -37.5% / -45% off high': ([0, -.107, -.214], [1, 1, 1]), 'martingale 1/2/4 at the same steps': ([0, -.107, -.214], [1, 2, 4])}
for start in ('2005-01-01', '2020-01-01'):
    T = trades(start); print(f"\nsignals since {start[:4]}: {len(T)}")
    for n, (s, u) in CFG.items():
        R = run(T, s, u); print(f"  {n:62s} mean {R.mean():+6.1%}  median {np.median(R):+6.1%}  win {np.mean(R > 0):4.0%}  worst {R.min():+5.0%}")
