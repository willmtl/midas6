"""Fetch for new ideas 95-100 (2026-12-26): EODHD daily bars (2005 ->) for ETFs whose cached daily history (P.px / bars/)
starts only in 2016-12. One request per ticker, 0.5 s apart; skips existing files.
Writes engine/.cache/eod_daily/<TK>.parquet (date index; open/high/low/close/adjusted_close/volume)."""
import os, json, time, sys, urllib.request
import pandas as pd
K = os.environ['EODHD_API_KEY']; OUT = 'engine/.cache/eod_daily'; os.makedirs(OUT, exist_ok=True)
for tk in sys.argv[1].split(','):
    fn = f'{OUT}/{tk}.parquet'
    if os.path.exists(fn): continue
    u = f'https://eodhd.com/api/eod/{tk}.US?from=2005-01-01&to=2026-12-26&fmt=json&api_token={K}'
    d = pd.DataFrame(json.load(urllib.request.urlopen(u, timeout=60)))
    if len(d) == 0: print(tk, 'none'); continue
    d = d.set_index(pd.to_datetime(d.pop('date'))); d.to_parquet(fn)
    print(tk, len(d), d.index[0].date(), d.index[-1].date()); time.sleep(.5)
