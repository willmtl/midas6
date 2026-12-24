# Idea 94: dated-futures basis vs perpetual funding disagree -> does BTC move more than options charge?
# Basis: Binance coin-M current-quarter continuous futures (CME basis has no free history; this is the dated-futures proxy),
# annualized with the days left to the quarterly expiry (last Friday of Mar/Jun/Sep/Dec). Funding: Binance USD-M daily sum.
# Option charge: Deribit DVOL (30d implied, BTC), 2021-03+. Outcome: realized |log move| over 7 and 30 days / implied move.
import json, urllib.request, os, pandas as pd, numpy as np
if not os.path.exists('bn_quarter.parquet'):
    rows, s = [], 1577836800000
    while True:
        k = json.load(urllib.request.urlopen(f'https://dapi.binance.com/dapi/v1/continuousKlines?pair=BTCUSD&contractType=CURRENT_QUARTER&interval=1d&startTime={s}&limit=1500', timeout=60))
        if not k: break
        rows += k; s = k[-1][0] + 86400000
        if len(k) < 1500: break
    Q = pd.DataFrame(rows).iloc[:, [0, 4]]; Q.columns = ['t', 'fut']; Q.index = pd.to_datetime(Q.t, unit='ms'); Q[['fut']].astype(float).to_parquet('bn_quarter.parquet')
Q = pd.read_parquet('bn_quarter.parquet').fut
K = pd.read_parquet('bn_klines.parquet').close; K.index = pd.to_datetime(K.index)
F = pd.read_parquet('bn_funding.parquet').funding * 365     # annualized
V = pd.read_parquet('dvol_BTC.parquet').dvol / 100
def expiry(d):
    for m in (3, 6, 9, 12, 15):
        y, mm = d.year + (m - 1) // 12, (m - 1) % 12 + 1
        last = pd.Timestamp(y, mm, 1) + pd.offsets.MonthEnd(0)
        fri = last - pd.Timedelta(days=(last.weekday() - 4) % 7)
        if fri > d: return fri
D = pd.DataFrame(dict(fut=Q, spot=K, fund=F, iv=V)).dropna()
dte = np.array([(expiry(d) - d).days for d in D.index])
D['basis'] = (D.fut / D.spot - 1) * 365 / np.maximum(dte, 7)
D.loc[dte < 7, 'basis'] = np.nan                                  # roll week: skip
lr = np.log(D.spot)
for h in (7, 30):
    D[f'mv{h}'] = (lr.shift(-h) - lr).abs() / (D.iv * np.sqrt(h / 365))   # realized move in implied-move units
    D[f'r{h}'] = lr.shift(-h) - lr
z = lambda s: (s - s.rolling(180, min_periods=90).mean()) / s.rolling(180, min_periods=90).std()
D['zb'], D['zf'] = z(D.basis).shift(1), z(D.fund).shift(1)        # known before the day
g = D.zb - D.zf   # strict opposite-sign z > 1 gives 1 day each (basis and funding correlate 0.66): use the gap instead
D['conf'] = np.where((g > 1.5) & (D.zb > 0) & (D.zf < 0), 'basis hot, funding cold', np.where((g < -1.5) & (D.zb < 0) & (D.zf > 0), 'basis cold, funding hot', 'other'))
D['conf_strict'] = np.where((D.zb > 1) & (D.zf < -1), 'basis hot, funding cold', np.where((D.zb < -1) & (D.zf > 1), 'basis cold, funding hot', np.where((D.zb > 1) & (D.zf > 1), 'both hot', np.where((D.zb < -1) & (D.zf < -1), 'both cold', 'other'))))
D = D.dropna(subset=['zb', 'zf', 'mv30'])
print('corr basis vs funding (daily):', round(D.basis.corr(D.fund), 2))
for name, per in (('IS 2021-23', D[:'2023']), ('OOS 2024+', D['2024':])):
    print(f'\n{name}')
    for c, g in per.groupby('conf'):
        ep = (g.index.to_series().diff().dt.days != 1).sum()
        print(f"  {c:24s} days {len(g):4d} episodes {ep:3d} | 7d move/implied median {g.mv7.median():.2f} p90 {g.mv7.quantile(.9):.2f} | 30d median {g.mv30.median():.2f} p90 {g.mv30.quantile(.9):.2f} | share 30d > 1 implied {(g.mv30 > 1).mean():.2f} | r30 median {g.r30.median():+.3f}")
D.to_parquet('basis_funding.parquet')
