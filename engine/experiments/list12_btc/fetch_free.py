# Free daily data for List 12 ideas 91-100 into the working folder given as argv[1]:
# yfinance closes, Deribit DVOL (BTC, ETH), Coin Metrics stablecoin prices.
import sys, json, time, urllib.request, urllib.parse, pandas as pd, yfinance as yf
out = sys.argv[1]
tk = ['BTC-USD', 'ETH-USD', 'IBIT', 'ETHA', 'QQQ', 'SPY', 'MARA', 'RIOT', 'CLSK', 'CIFR', 'HUT', 'KRE', 'XLF', 'GLD', 'UUP', 'TLT', 'BITO', 'COIN', '^VIX']
Y = yf.download(tk, start='2014-01-01', progress=False, auto_adjust=True, group_by='ticker')
Y.to_parquet(f'{out}/yf.parquet'); print('yf', Y.shape)
def get(u):
    for t in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'x'}), timeout=60))
        except Exception as x:
            print('retry', x); time.sleep(3)
for c in ('BTC', 'ETH'):
    rows, end = [], int(time.time() * 1000)
    while True:
        r = get(f'https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={c}&start_timestamp=1609459200000&end_timestamp={end}&resolution=1D')['result']
        rows += r['data']
        if not r.get('continuation'): break
        end = r['continuation']
    D = pd.DataFrame(rows, columns=['t', 'o', 'h', 'l', 'c']).drop_duplicates('t')
    D.index = pd.to_datetime(D.t, unit='ms'); D.sort_index()[['c']].rename(columns={'c': 'dvol'}).to_parquet(f'{out}/dvol_{c}.parquet'); print(c, len(D), D.index.min())
for a in ('usdt', 'usdc'):
    u = 'https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?' + urllib.parse.urlencode(dict(assets=a, metrics='PriceUSD,CapMrktCurUSD', frequency='1d', page_size=10000, start_time='2017-01-01'))
    rows = []
    while u:
        j = get(u); rows += j['data']; u = j.get('next_page_url')
    S = pd.DataFrame(rows); S.index = pd.to_datetime(S.time).dt.tz_localize(None); S = S[['PriceUSD', 'CapMrktCurUSD']].astype(float)
    S.to_parquet(f'{out}/cm_{a}_px.parquet'); print(a, len(S))
