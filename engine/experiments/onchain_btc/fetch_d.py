import requests, pandas as pd, numpy as np, time, io, yfinance as yf
# FRED public CSV
F = {}
for s in ['DTWEXBGS', 'VIXCLS', 'WALCL', 'WTREGEN', 'RRPONTSYD', 'M2SL', 'DGS10', 'T10Y2Y', 'BAMLH0A0HYM2', 'DFII10', 'FEDFUNDS', 'T5YIE']:
    t = requests.get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}', timeout=60).text
    d = pd.read_csv(io.StringIO(t)); d.columns = ['d', s]; F[s] = pd.to_numeric(d.set_index(pd.to_datetime(d.d))[s], errors='coerce'); time.sleep(.5)
pd.DataFrame(F).to_parquet('fred.parquet'); print('fred', {k: str(v.dropna().index.min().date()) for k, v in F.items()})
Y = yf.download(['GC=F', 'QQQ', 'ETH-USD', 'SPY', 'TLT', 'CL=F'], start='2010-01-01', progress=False, auto_adjust=True)['Close']; Y.to_parquet('yf_macro.parquet'); print('yf', Y.shape)
# Coinbase daily candles (public exchange API, 300 per request)
rows, end = [], pd.Timestamp('2026-12-24')
while end > pd.Timestamp('2015-07-20'):
    st = end - pd.Timedelta(days=299)
    j = requests.get('https://api.exchange.coinbase.com/products/BTC-USD/candles', params=dict(granularity=86400, start=st.isoformat(), end=end.isoformat()), timeout=60, headers={'User-Agent': 'research-client'}).json()
    if not isinstance(j, list) or not j: break
    rows += j; end = st - pd.Timedelta(days=1); time.sleep(.4)
C = pd.DataFrame(rows, columns=['t', 'lo', 'hi', 'op', 'cl', 'vol']); C.index = pd.to_datetime(C.t, unit='s'); C = C.sort_index()[~C.index.duplicated()]
C.to_parquet('cb_daily.parquet'); print('coinbase', len(C), C.index.min().date())
# Binance hourly klines
rows, s = [], int(pd.Timestamp('2017-08-17').timestamp() * 1000)
while True:
    d = requests.get('https://api.binance.com/api/v3/klines', params=dict(symbol='BTCUSDT', interval='1h', limit=1000, startTime=s), timeout=60).json()
    if not d: break
    rows += d; s = d[-1][0] + 3600_000
    if len(d) < 1000: break
    time.sleep(.25)
H = pd.DataFrame([r[:6] for r in rows], columns=['t', 'o', 'h', 'l', 'c', 'v']).astype(float); H.index = pd.to_datetime(H.t, unit='ms'); H.to_parquet('bn_hourly.parquet'); print('binance hourly', len(H), H.index.min())
