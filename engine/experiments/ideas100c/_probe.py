import json, pandas as pd, numpy as np
d = json.load(open('engine/.cache/top100_pit.json')); print(type(d), list(d)[:3] if isinstance(d, dict) else d[:2])
k = sorted(d)[-1]; print(k, d[k][:6] if isinstance(d[k], list) else d[k])
e = pd.read_parquet('engine/.cache/earnings/NVDA.parquet'); print(e.head(8).to_string()); print(e.when.value_counts(dropna=False))
B = pd.read_parquet('engine/.cache/btc_legs.parquet'); print(B.columns.tolist())
for c in [c for c in B.columns if c.startswith('pos')]:
    p = B[c] > 0; st = p & ~p.shift(1, fill_value=False); print(c, st.sum(), st[st].index[st[st].index >= '2024-11-19'].strftime('%Y-%m-%d').tolist())
