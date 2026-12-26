"""12-25 #93 Binance new-listing drift, spot buy-only (2026-12-26). Announcements: binance_listings/listings.parquet ('Will
List' / 'Binance Lists' spot titles); prices: binance_listings/klines1h.parquet (1h klines from 24 h before to ~8 days after,
USDT pair else BTC pair). Entry = close of the first 1h bar that opens at or after the announcement (for a new token: the first
traded hour); exits +1h, +24h, +7d (168 bars) at the bar close; cost 0.1% per side; excess vs BTC over the same hours
(crypto1h BTC-USD, from 2020-10; earlier events raw only). Pairs delisted since are missing (survivorship: flatters results).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/n93_listings.py"""
import numpy as np, pandas as pd
C = 'engine/.cache/'
L = pd.read_parquet(C + 'binance_listings/listings.parquet'); K = pd.read_parquet(C + 'binance_listings/klines1h.parquet')
idc = 'id' if 'id' in L.columns else L.columns[0]
L = L.rename(columns={idc: 'ann_id'})[['ann_id', 'releaseDate', 'title']]
B = pd.read_parquet(C + 'crypto1h/BTC-USD.CC_20261223.parquet')
tc = 'dt'
bt = pd.to_datetime(B[tc], utc=True)
btc = pd.Series(B['close'].to_numpy(), bt.dt.floor('h')).sort_index(); btc = btc[~btc.index.duplicated()]
K = K.merge(L, on='ann_id'); K['ts'] = pd.to_datetime(K.t, unit='ms', utc=True)
rows = []
for (a, s), g in K.sort_values('t').groupby(['ann_id', 'sym']):
    rel = int(g.releaseDate.iloc[0]); pre = (g.t < rel).sum(); post = g[g.t >= rel].reset_index(drop=True)
    if len(post) < 2: continue
    e = post.c.iloc[0]; te = post.ts.iloc[0] + pd.Timedelta(hours=1)
    r = {'ann': a, 'sym': s, 'quote': g['quote'].iloc[0], 'rel': pd.to_datetime(rel, unit='ms', utc=True), 'new': pre == 0,
         'wait_h': (post.t.iloc[0] - rel) / 3.6e6, 'pre24': (g[g.t < rel].c.iloc[-1] / g.c.iloc[0] - 1) if pre > 1 else np.nan}
    for lbl, h in (('1h', 1), ('24h', 24), ('7d', 168)):
        if len(post) > h and (post.t.iloc[h] - post.t.iloc[0]) / 3.6e6 <= h * 1.05:
            r[lbl] = post.c.iloc[h] / e * (1 - 1e-3) ** 2 - 1
            b0, b1 = btc.get(te), btc.get(te + pd.Timedelta(hours=h))
            r['x' + lbl] = r[lbl] - (b1 / b0 - 1) if b0 and b1 and r['quote'] == 'USDT' else (r[lbl] if r['quote'] == 'BTC' else np.nan)
    rows.append(r)
R = pd.DataFrame(rows); R['yr'] = R.rel.dt.year
print(f"events with a priced post-announcement hour: {len(R)} ({R.rel.min():%Y-%m} .. {R.rel.max():%Y-%m}); new tokens {R.new.sum()}, "
      f"already trading elsewhere on Binance {(~R.new).sum()}; BTC-quoted {(R['quote'] == 'BTC').sum()}; median wait to first bar {R.wait_h.median():.1f} h")
print(f"already-trading tokens: 24h run-up before the announcement median {R.pre24.median()*100:+.1f}% (n {R.pre24.notna().sum()})")
def st(x, k=10):
    x = x.dropna().sort_values(); ex = x.iloc[:-k] if len(x) > k else x.iloc[:0]
    return (f"n {len(x):4d} med {x.median()*100:+6.1f}% mean {x.mean()*100:+6.1f}% hit {(x > 0).mean():.0%} p10 {x.quantile(.1)*100:+6.1f}% "
            f"ex best {k} mean {ex.mean()*100:+6.1f}%")
for grp, m in (('all', R.ann.notna()), ('new tokens', R.new), ('already trading', ~R.new)):
    for half, h in (('IS <=2023', R.yr <= 2023), ('OOS 2024+', R.yr >= 2024)):
        for lbl in ('1h', '24h', '7d'):
            print(f"#93 {grp:15s} {half:9s} {lbl:3s} raw {st(R.loc[m & h, lbl])} | vs BTC {st(R.loc[m & h, 'x' + lbl])}")
print('\n#93 7d raw by year: ' + ', '.join(f"{y}: n {len(g)} med {g['7d'].median()*100:+.1f}%" for y, g in R.groupby('yr')))
print('#93 24h raw by year: ' + ', '.join(f"{y}: n {len(g)} med {g['24h'].median()*100:+.1f}%" for y, g in R.groupby('yr')))
