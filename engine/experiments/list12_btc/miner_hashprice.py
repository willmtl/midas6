# Idea 96: miner economics vs BTC exposure. Hashprice = (issuance + fees in USD) / hash rate (Coin Metrics);
# margin proxy = hashprice / US average electricity price (FRED APU000072610, monthly, available mid next month).
# Signal: 30d change of the margin proxy in its top / bottom 20% (expanding thresholds, no look-ahead).
# Outcome: miner basket (MARA, RIOT, CLSK equal weight) 20d log return minus beta x BTC 20d (beta from trailing 120d).
# Run from the working folder holding cm_btc.parquet, elec.csv, yf.parquet.
import pandas as pd, numpy as np
B = pd.read_parquet('cm_btc.parquet'); B.index = pd.to_datetime(B.index).tz_localize(None)
hp = (B.IssTotUSD + B.FeeTotNtv * B.PriceUSD) / B.HashRate
el = pd.read_csv('elec.csv', index_col=0, parse_dates=True).iloc[:, 0]
el.index = el.index + pd.offsets.MonthEnd(1) + pd.Timedelta(days=15)
el = el.reindex(hp.index.union(el.index)).ffill().reindex(hp.index)
m = (hp / el).rolling(7).mean(); dm = np.log(m / m.shift(30))
Y = pd.read_parquet('yf.parquet')
px = pd.DataFrame({k: Y[k]['Close'] for k in ('MARA', 'RIOT', 'CLSK', 'BTC-USD')})
px = px.loc[px.MARA.notna() & px['BTC-USD'].notna()]
mr = np.log(px[['MARA', 'RIOT', 'CLSK']]).diff().mean(axis=1); br = np.log(px['BTC-USD']).diff()
beta = mr.rolling(120).cov(br) / br.rolling(120).var()
f20 = lambda s: s.rolling(20).sum().shift(-20)
res = f20(mr) - beta * f20(br)
sig = dm.reindex(px.index, method='ffill').shift(1)
hi = sig > sig.expanding(250).quantile(.8); lo = sig < sig.expanding(250).quantile(.2)
D = pd.DataFrame(dict(res=res, raw=f20(mr), btc=f20(br), hi=hi, lo=lo)).dropna()['2019':]
for name, per in (('IS 2019-23', D[:'2023']), ('OOS 2024+', D['2024':])):
    o = per[~per.hi & ~per.lo]
    for s in ('hi', 'lo'):
        g = per[per[s]]; g20 = g.iloc[::20]
        print(f"{name} margin {s}: days {len(g)}, every-20th n {len(g20)} median {g20.res.median():+.3f}; residual 20d median {g.res.median():+.3f} "
              f"(p10 {g.res.quantile(.1):+.3f}, p90 {g.res.quantile(.9):+.3f}, win {(g.res > 0).mean():.2f}); other days {o.res.median():+.3f}; "
              f"raw miner {g.raw.median():+.3f}, BTC {g.btc.median():+.3f}")
