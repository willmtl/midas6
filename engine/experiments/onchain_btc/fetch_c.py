import requests, pandas as pd, time
fg = requests.get('https://api.alternative.me/fng/?limit=0&format=json', timeout=60).json()['data']
F = pd.Series({pd.Timestamp(int(x['timestamp']), unit='s').normalize(): float(x['value']) for x in fg}).sort_index()
F.to_frame('fng').to_parquet('fng.parquet'); print('fear-greed', len(F), F.index.min().date())
rows, url = [], 'https://community-api.coinmetrics.io/v4/timeseries/asset-metrics'
p = dict(assets='btc', metrics='AdrActCnt,TxCnt,AdrBalCnt', frequency='1d', page_size=10000, start_time='2010-01-01', ignore_unsupported_errors='true')
while True:
    j = requests.get(url, params=p, timeout=120).json(); rows += j.get('data', [])
    if 'next_page_token' not in j: break
    p['next_page_token'] = j['next_page_token']; time.sleep(1)
D = pd.DataFrame(rows); D.index = pd.to_datetime(D.pop('time')).dt.tz_localize(None).dt.normalize(); D = D.drop(columns='asset').apply(pd.to_numeric)
D.to_parquet('cm_extra.parquet'); print('coinmetrics extra', D.shape, list(D.columns), D.index.min().date())
