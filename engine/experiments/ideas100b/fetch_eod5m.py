"""Fetch for new idea 92 (2026-12-26): EODHD 5-minute bars, 2020 onward, for the Nasdaq-listed names that have been in the
largest 20 since 2020 (cached bars5m coverage of megacaps is patchy), plus IBIT and BTC-USD.CC for idea 93. 100-day requests, 0.5 s apart.
Writes engine/.cache/eod5m/<TK>.parquet (UTC index, open/high/low/close/volume)."""
import os, json, time, sys, urllib.request
import pandas as pd
K = os.environ['EODHD_API_KEY']; OUT = 'engine/.cache/eod5m'; os.makedirs(OUT, exist_ok=True)
TK = sys.argv[1].split(',')
for tk in TK:
    fn = f'{OUT}/{tk.split(".")[0]}.parquet'
    if os.path.exists(fn): continue
    L = []; t0 = int(pd.Timestamp('2020-01-01', tz='UTC').timestamp()); end = int(pd.Timestamp('2026-12-26', tz='UTC').timestamp())
    while t0 < end:
        t1 = min(t0 + 100 * 86400, end)
        u = f'https://eodhd.com/api/intraday/{tk if '.' in tk else tk + '.US'}?interval=5m&from={t0}&to={t1}&fmt=json&api_token={K}'
        for a in range(3):
            try: j = json.loads(urllib.request.urlopen(u, timeout=120).read()); break
            except Exception as e: print('retry', tk, e, flush=True); time.sleep(5)
        else: j = []
        time.sleep(.5)
        if j: L.append(pd.DataFrame(j))
        t0 = t1
    if not L: print(tk, 'none'); continue
    d = pd.concat(L).drop_duplicates('timestamp'); d.index = pd.to_datetime(d.timestamp, unit='s', utc=True)
    d[['open', 'high', 'low', 'close', 'volume']].sort_index().to_parquet(fn); print(tk, len(d), d.index[0].date(), d.index[-1].date(), flush=True)
