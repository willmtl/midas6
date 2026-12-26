"""Fetch Deribit BTC DVOL daily (resolution 1D) back to its 2021-03 start -> engine/.cache/deribit/dvol_btc_1d_<date>.parquet.
Public endpoint public/get_volatility_index_data (no key). Used by new ideas 45 and 52 for an in-sample period."""
import requests, pandas as pd, time
u = 'https://www.deribit.com/api/v2/public/get_volatility_index_data'
end = int(pd.Timestamp('2026-12-26', tz='UTC').timestamp() * 1000); rows = []
while True:
    r = requests.get(u, params=dict(currency='BTC', start_timestamp=0, end_timestamp=end, resolution='1D'), timeout=30).json()['result']
    d = r['data']
    if not d: break
    rows += d; print(len(d), pd.to_datetime(d[0][0], unit='ms'), pd.to_datetime(d[-1][0], unit='ms'))
    if r.get('continuation') is None or len(d) < 2: break
    end = r['continuation']; time.sleep(.3)
x = pd.DataFrame(rows, columns=['t', 'o', 'h', 'l', 'c']).drop_duplicates('t').sort_values('t')
x.index = pd.to_datetime(x.t, unit='ms'); x.to_parquet('engine/.cache/deribit/dvol_btc_1d_20261226.parquet')
print(x.shape, x.index.min(), x.index.max())
