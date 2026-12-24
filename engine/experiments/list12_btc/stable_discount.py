# Idea 93: BTC after a stablecoin discount (USDT or USDC daily price < 0.99/0.995, Coin Metrics), one row per episode.
import pandas as pd, numpy as np
Y = pd.read_parquet('yf.parquet'); btc = Y['BTC-USD']['Close'].dropna()
rows = []
for a in ('usdt', 'usdc'):
    S = pd.read_parquet(f'cm_{a}_px.parquet').PriceUSD
    for th in (.995, .99):
        d = S[S < th].index; last = None
        for t in d:
            if last is not None and (t - last).days < 30:
                last = t; continue
            last = t
            i = btc.index.searchsorted(t + pd.Timedelta(days=1))   # first close after the discount day
            if i + 20 >= len(btc): continue
            p = btc.iloc[i]; f = btc.iloc[i:i + 21]
            rows.append(dict(coin=a, th=th, day=t.date(), px=S[t], r5=btc.iloc[i + 5] / p - 1, r20=btc.iloc[i + 20] / p - 1, worst20=f.min() / p - 1))
E = pd.DataFrame(rows); pd.set_option('display.width', 200)
print(E.round(3).to_string(index=False))
r = btc.pct_change()
base20 = (btc.shift(-20) / btc - 1).dropna(); w20 = (btc[::-1].rolling(21).min()[::-1] / btc - 1).dropna()
print(f"\nall days 2017+: r20 median {base20['2017':].median():.3f}, p10 {base20['2017':].quantile(.1):.3f}; worst20 median {w20['2017':].median():.3f}, p10 {w20['2017':].quantile(.1):.3f}, share < -10% {(w20['2017':] < -.1).mean():.2f}")
for (c, th), g in E.groupby(['coin', 'th']):
    print(c, th, 'episodes', len(g), 'r20 median', round(g.r20.median(), 3), 'worst20 median', round(g.worst20.median(), 3), 'share worst20 < -10%', round((g.worst20 < -.1).mean(), 2))
