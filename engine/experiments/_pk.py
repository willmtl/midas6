import pandas as pd
x = pd.read_parquet('engine/.cache/ipos_all.parquet'); print(x.columns.tolist()); print(x.iloc[100].to_string()); print(x.notna().mean().round(2).to_string())
