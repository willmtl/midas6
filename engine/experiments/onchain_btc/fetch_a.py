import json, time, urllib.request, urllib.parse, pandas as pd
def get(u):
    for t in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'research-client'}), timeout=120))
        except Exception as e: print('retry', e); time.sleep(5 * (t + 1))
    raise SystemExit('failed ' + u)
def cm(asset, metrics):
    rows, u = [], 'https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?' + urllib.parse.urlencode(
        dict(assets=asset, metrics=','.join(metrics), frequency='1d', page_size=10000, start_time='2010-01-01', ignore_unsupported_errors='true'))
    while u:
        d = get(u); rows += d['data']; u = d.get('next_page_url'); time.sleep(.5)
    df = pd.DataFrame(rows); df['time'] = pd.to_datetime(df.time).dt.tz_localize(None).dt.normalize()
    return df.set_index('time').drop(columns='asset').apply(pd.to_numeric, errors='coerce')
B = cm('btc', ['PriceUSD','CapMrktCurUSD','CapMVRVCur','SplyCur','SplyExNtv','FlowInExNtv','FlowOutExNtv','IssTotUSD','FeeTotNtv','HashRate','AdrActCnt','TxCnt'])
B.to_parquet('cm_btc.parquet'); print('btc', B.shape, B.index.min().date(), B.index.max().date(), B.notna().sum().to_dict())
U = cm('usdt', ['CapMrktCurUSD']); U.to_parquet('cm_usdt.parquet'); print('usdt', U.shape, U.index.min().date())
# Binance spot daily klines (taker buy base volume = col 9)
k, s = [], 1502928000000
while True:
    d = get(f'https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=1000&startTime={s}')
    if not d: break
    k += d; s = d[-1][0] + 86400000
    if len(d) < 1000: break
K = pd.DataFrame(k).iloc[:, [0, 4, 5, 9]]; K.columns = ['t', 'close', 'vol', 'taker_buy']
K.index = pd.to_datetime(K.t, unit='ms'); K = K.drop(columns='t').astype(float); K.to_parquet('bn_klines.parquet'); print('klines', K.shape, K.index.min().date())
# Binance USD-M funding history
f, s = [], 1567296000000
while True:
    d = get(f'https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=1000&startTime={s}')
    if not d: break
    f += d; s = d[-1]['fundingTime'] + 1
    if len(d) < 1000: break
F = pd.DataFrame(f); F.index = pd.to_datetime(F.fundingTime, unit='ms'); F = F.fundingRate.astype(float)
F.resample('1D').sum().to_frame('funding').to_parquet('bn_funding.parquet'); print('funding', len(F), F.index.min().date())
