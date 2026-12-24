# Tradability of the BTC OI reset rule (btc_liq_oi.py reset()): 10 bp a side, entry 0/1/2 days late, OOS by year.
import numpy as np, pandas as pd
D = pd.read_parquet('engine/.cache/bybit_btc_oi.parquet'); D = D[~D.index.duplicated()]; ret = D.px.pct_change().fillna(0)
def reset(X, L, S, H, lag=0, c=0.0):
    oi = D.oi.values; mx = D.oi.rolling(30).max().values; pos = np.zeros(len(D)); armed = -1; n = 0
    for t in range(max(L, 30), len(D)):
        if oi[t] <= oi[t - L] and oi[t] <= (1 - X) * mx[t]: armed = t
        w = oi[t - S + 1:t + 1]
        if armed >= 0 and t - armed <= 30 and w.max() / w.min() - 1 <= .05 and pos[t] == 0:
            pos[t + 1 + lag:t + 1 + lag + H] = 1; n += 1; armed = -1
    p = pd.Series(pos, D.index); r = ret * p - c * p.diff().abs().fillna(0)
    return r, n
def st(r):
    e = (1 + r).cumprod(); y = len(r) / 365; sh = r.mean() / r.std() * 365 ** .5
    return f"{(e.iloc[-1] ** (1 / y) - 1) * 100:5.1f}/{sh:4.2f}/{(e / e.cummax() - 1).min() * 100:5.1f}"
IS, OOS = D.index < '2024-01-01', D.index >= '2024-01-01'
for L, H in ((30, 20), (30, 40), (90, 20), (90, 40)):
    for lag, c in ((0, 0), (0, .001), (1, .001), (2, .001)):
        r, n = reset(.10, L, 7, H, lag, c)
        print(f"L{L} H{H} lag{lag} cost{c*1e4:3.0f}bp n{n} | IS {st(r[IS])} | OOS {st(r[OOS])}")
    r, n = reset(.10, L, 7, H, 0, .001); y = r[OOS]
    yr = (1 + y).groupby(y.index.year).prod() - 1; print('   OOS by year:', ' '.join(f"{k}:{v*100:+.0f}%" for k, v in yr.items()))
