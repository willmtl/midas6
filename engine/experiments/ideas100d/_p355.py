import pandas as pd, glob
for f in ['engine/.cache/sec_xbrl/frames/CashAndCashEquivalentsAtCarryingValue.parquet', 'engine/.cache/dividends/AAPL.parquet']:
    d = pd.read_parquet(f); print(f, d.shape); print(d.head(3).to_string()); print(d.dtypes.to_string())
fs = glob.glob('engine/.cache/edgar/8k/*.parquet'); print(len(fs)); d = pd.read_parquet(fs[0]); print(d.shape); print(d.head(3).to_string()[:1500]); print(d.columns.tolist())
x = pd.read_csv('engine/reports/buyback_authsize_ext_rows.csv'); print(x.shape, x.win.value_counts().to_dict()); print(x.acc.str[11:13].value_counts().sort_index().to_dict())
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv'); print(E.shape, ((E.sz>=.05)&(E.mcap>=1e9)).sum())
