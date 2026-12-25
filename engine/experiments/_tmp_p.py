import socket, os; socket.setdefaulttimeout(30)
import engine.data as D, pandas as pd
os.makedirs('engine/.cache/econ', exist_ok=True)
p = 'engine/.cache/econ/us_events_2020_2026.parquet'
if not os.path.exists(p):
    out = []
    for m in pd.date_range('2020-01-01', '2026-12-01', freq='MS'):
        e = (m + pd.offsets.MonthEnd(0)).strftime('%Y-%m-%d')
        r = D._eodhd('economic-events', **{'from': m.strftime('%Y-%m-%d'), 'to': e, 'country': 'US', 'limit': 1000})
        out += r; print(m.strftime('%Y-%m'), len(r), flush=True) if m.month == 1 else None
    pd.DataFrame(out).to_parquet(p)
d = pd.read_parquet(p); print(len(d), d.dropna(subset=['actual', 'estimate']).type.value_counts().head(25).to_string())
b = pd.DataFrame(D._eodhd('eod/BDRY', **{'from': '2018-01-01', 'fmt': 'json'})); b.to_parquet('engine/.cache/econ/BDRY_eod.parquet'); print('BDRY', len(b))
