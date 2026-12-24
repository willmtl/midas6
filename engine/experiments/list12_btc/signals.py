# Adopted BTC sleeve signals (definitions in sleeve_concentration.py header). Run from the folder holding yf / cm_btc / bybit_btc_oi.
import numpy as np, pandas as pd
Y = pd.read_parquet('yf.parquet'); b = Y['BTC-USD'].dropna(); q = Y['QQQ'].Close.dropna()
B = pd.read_parquet('cm_btc.parquet'); B.index = pd.to_datetime(B.index).tz_localize(None)
nupl = (1 - 1 / B.CapMVRVCur).reindex(b.index).ffill()
up, dn = b.High.diff(), -b.Low.diff()
tr = pd.concat([b.High - b.Low, (b.High - b.Close.shift()).abs(), (b.Low - b.Close.shift()).abs()], axis=1).max(axis=1)
pdi = pd.Series(np.where((up > dn) & (up > 0), up, 0), b.index).ewm(alpha=1 / 14).mean() / tr.ewm(alpha=1 / 14).mean()
mdi = pd.Series(np.where((dn > up) & (dn > 0), dn, 0), b.index).ewm(alpha=1 / 14).mean() / tr.ewm(alpha=1 / 14).mean()
qok = (q > q.rolling(200).mean()).reindex(b.index).ffill().fillna(False)
sig = (b.Close > b.Close.shift(20)) & (nupl > nupl.rolling(180).mean()) & (pdi > mdi) & qok
ret = b.Close.pct_change().fillna(0)
pos_m = sig.shift(1).fillna(False).astype(float)
D = pd.read_parquet('bybit_btc_oi.parquet'); D = D[~D.index.duplicated()]; D.index = pd.to_datetime(D.index).tz_localize(None).normalize()
oi = D.oi.values; mx = D.oi.rolling(30).max().values; pr = np.zeros(len(D)); armed = -1
for t in range(30, len(D)):
    if oi[t] <= oi[t - 30] and oi[t] <= .9 * mx[t]: armed = t
    w = oi[t - 6:t + 1]
    if armed >= 0 and t - armed <= 30 and w.max() / w.min() - 1 <= .05 and pr[t] == 0:
        pr[t + 1:t + 21] = 1; armed = -1
pos_r = pd.Series(pr, D.index).reindex(b.index).fillna(0)
