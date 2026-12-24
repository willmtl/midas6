import pandas as pd, glob
fs=sorted(glob.glob('engine/.cache/bars5m/QQQ/*.parquet'))
for f in (fs[0], fs[1000], fs[-1]):
    x=pd.read_parquet(f); print(f, type(x.index), x.columns.tolist(), x.head(1).to_dict('records'))
