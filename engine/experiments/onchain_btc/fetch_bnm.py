# Binance USD-M daily metrics archive (5-min OI, top-trader and global long/short ratios, taker long/short volume ratio) -> daily means.
import io, zipfile, urllib.request, pandas as pd, datetime as dt, os, concurrent.futures as cf
def one(d):
    f = f'bnm/{d}.parquet'
    if os.path.exists(f): return f
    u = f'https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-{d}.zip'
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'research-client'}), timeout=60).read()
        df = pd.read_csv(zipfile.ZipFile(io.BytesIO(b)).open(zipfile.ZipFile(io.BytesIO(b)).namelist()[0]))
        num = df.drop(columns=[c for c in ('create_time', 'symbol') if c in df]).apply(pd.to_numeric, errors='coerce')
        row = num.mean().to_frame().T; row['oi_last'] = num['sum_open_interest_value'].iloc[-1] if 'sum_open_interest_value' in num else None
        row.index = [pd.Timestamp(d)]; row.to_parquet(f); return f
    except Exception as e:
        return None
days = [str(dt.date(2021, 12, 1) + dt.timedelta(i)) for i in range((dt.date(2026, 12, 22) - dt.date(2021, 12, 1)).days + 1)]
with cf.ThreadPoolExecutor(8) as ex: res = list(ex.map(one, days))
ok = [f for f in res if f]; print('days', len(ok), 'of', len(days))
pd.concat(pd.read_parquet(f) for f in ok).sort_index().to_parquet('bn_metrics.parquet'); print('saved')
