import pandas as pd, numpy as np
B = pd.read_parquet('cm_btc.parquet'); U = pd.read_parquet('cm_usdt.parquet').CapMrktCurUSD
K = pd.read_parquet('bn_klines.parquet'); F = pd.read_parquet('bn_funding.parquet').funding
P = B.PriceUSD.dropna(); idx = P.index; r = P.pct_change().fillna(0)
MV = B.CapMVRVCur.reindex(idx); NUPL = 1 - 1 / MV; RP = (B.CapMrktCurUSD / MV / B.SplyCur).reindex(idx)
z = lambda s, n=365: (s - s.rolling(n, min_periods=200).mean()) / s.rolling(n, min_periods=200).std()
def latch(on, off):   # True from an 'on' day until an 'off' day
    s = pd.Series(np.nan, idx); s[on.reindex(idx).fillna(False)] = 1; s[off.reindex(idx).fillna(False)] = 0; return s.ffill().fillna(0).astype(bool)
pl = (z(NUPL) + z(MV)) / 2
rev = (B.IssTotUSD + B.FeeTotNtv * B.PriceUSD).reindex(idx); puell = rev / rev.rolling(365).mean()
hr = B.HashRate.reindex(idx)
ex = B.SplyExNtv.reindex(idx); nf = (B.FlowInExNtv - B.FlowOutExNtv).reindex(idx)
rv = r.rolling(30).std() * np.sqrt(365); shp = r.rolling(365).mean() / r.rolling(365).std() * np.sqrt(365)
usd = U.reindex(idx)
tk = (K.taker_buy / K.vol).reindex(idx); fu = F.reindex(idx)
trend = P > P.shift(20)
S = {   # name: (signal, kind) kind 'state' = filter (AND with trend), 'zone' = buy zone (OR with trend)
 'Bull-Bear cycle (P&L idx 30d MA > 365d MA)': ((pl.rolling(30).mean() > pl.rolling(365).mean()), 'state'),
 'MVRV > 1': (MV > 1, 'state'),
 'MVRV buy < 1, sell > 3': (latch(MV < 1, MV > 3), 'zone'),
 'NUPL > 0 (not deep bear)': (NUPL > 0, 'state'),
 'NUPL > its 180d SMA': (NUPL > NUPL.rolling(180).mean(), 'state'),
 'Price > realized price (investor-cap proxy)': (P > RP, 'state'),
 'BCI (NUPL+MVRV z) > 4y median': (pl > pl.rolling(1460, min_periods=365).median(), 'state'),
 'Exchange supply falling 30d (IFP proxy)': (ex.diff(30) < 0, 'state'),
 'Exchange netflow 7d < 0': (nf.rolling(7).sum() < 0, 'state'),
 'Miner Puell buy < 0.6, sell > 2': (latch(puell < .6, puell > 2), 'zone'),
 'Miner Puell > 1': (puell > 1, 'state'),
 'Hash ribbon 30d > 60d': (hr.rolling(30).mean() > hr.rolling(60).mean(), 'state'),
 '1m realized vol < 1y median': (rv < rv.rolling(365).median(), 'state'),
 'Sharpe 1y buy < 0, sell > 2': (latch(shp < 0, shp > 2), 'zone'),
 'Sharpe 1y > 0': (shp > 0, 'state'),
 'USDT market cap up 30d': (usd.pct_change(30) > 0, 'state'),
 'Taker buy ratio 7d > 90d avg': (tk.rolling(7).mean() > tk.rolling(90).mean(), 'state'),
 'Funding 30d below 1y median (not overheated)': (fu.rolling(30).sum() < fu.rolling(30).sum().rolling(365).median(), 'state'),
 'Funding 7d < 0 (shorts crowded)': (latch(fu.rolling(7).sum() < 0, trend.astype(bool) == False), 'zone'),
}
PER = {'2014-19': ('2014', '2019'), '2020-23': ('2020', '2023'), '2024+': ('2024', '2026')}
def strat(sig):
    pos = sig.reindex(idx).fillna(False).astype(float).shift(1).fillna(0)
    return pos * r - pos.diff().abs().fillna(0) * .001, pos
def st(x):
    e = (1 + x).cumprod(); y = len(x) / 365
    return (e.iloc[-1] ** (1 / y) - 1) * 100, x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan, (e / e.cummax() - 1).min() * 100
rows = []
ref = {'BTC buy-hold': pd.Series(True, idx), 'BTC 20d trend (current)': trend}
for name, sig in ref.items():
    x, pos = strat(sig); d = dict(indicator=name, test='reference', avail=str(idx[0].year))
    for k, (a, b) in PER.items(): c, s, m = st(x[a:b]); d[f'{k} Sh'] = s; d[f'{k} CAGR'] = c; d[f'{k} DD'] = m
    rows.append(d)
for name, (sig, kind) in S.items():
    first = sig.index[sig.notna() & (sig.astype(float).rolling(1).count() > 0)][0]
    avail = sig.dropna().index.min()
    for test, s2 in (('alone', sig), ('with trend', (trend & sig) if kind == 'state' else (trend | sig))):
        x, pos = strat(s2); d = dict(indicator=name, test=test + (' AND' if kind == 'state' and test != 'alone' else ' OR' if test != 'alone' else ''), avail='')
        for k, (a, b) in PER.items():
            xs = x[a:b]; c, s, m = st(xs) if len(xs) else (np.nan,) * 3; d[f'{k} Sh'] = s; d[f'{k} CAGR'] = c; d[f'{k} DD'] = m
        d['in mkt %'] = pos['2014':].mean() * 100; rows.append(d)
T = pd.DataFrame(rows)
tr = T[T.indicator == 'BTC 20d trend (current)'].iloc[0]
w = T[T.test.str.startswith('with trend')]
T['beats trend all 3'] = T.apply(lambda q: all(q[f'{k} Sh'] > tr[f'{k} Sh'] for k in PER) if q.test != 'reference' else '', axis=1)
pd.set_option('display.width', 260); pd.set_option('display.max_colwidth', 46)
cols = ['indicator', 'test'] + [f'{k} Sh' for k in PER] + ['2024+ CAGR', '2024+ DD', 'in mkt %', 'beats trend all 3']
print(T[cols].round(2).to_string(index=False))
T.to_csv('test_a.csv', index=False)
