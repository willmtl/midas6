"""Fetch for new idea 90 (2026-12-26): EODHD 5-minute bars of the VXN and VIX indexes, 2020 onward (EODHD intraday allows up
to 600 days per 5m request). Writes engine/.cache/vol_idx5m/<SYM>_5m.parquet (UTC timestamp index, open/high/low/close)."""
import os, json, time, urllib.request
import pandas as pd
K = os.environ['EODHD_API_KEY']; OUT = 'engine/.cache/vol_idx5m'; os.makedirs(OUT, exist_ok=True)
for sym in ('VXN', 'VIX'):
    L = []
    t0 = int(pd.Timestamp('2020-01-01', tz='UTC').timestamp()); end = int(pd.Timestamp('2026-12-26', tz='UTC').timestamp())
    while t0 < end:
        t1 = min(t0 + 100 * 86400, end)
        u = f'https://eodhd.com/api/intraday/{sym}.INDX?interval=5m&from={t0}&to={t1}&fmt=json&api_token={K}'
        j = json.loads(urllib.request.urlopen(u, timeout=120).read()); time.sleep(.5)
        if j: L.append(pd.DataFrame(j))
        print(sym, pd.Timestamp(t0, unit='s').date(), len(j), flush=True); t0 = t1
    d = pd.concat(L).drop_duplicates('timestamp'); d.index = pd.to_datetime(d.timestamp, unit='s', utc=True)
    d[['open', 'high', 'low', 'close']].sort_index().to_parquet(f'{OUT}/{sym}_5m.parquet'); print(sym, 'rows', len(d), d.index[0], d.index[-1])
