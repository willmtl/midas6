import pandas as pd
d = pd.read_parquet('engine/.cache/studies/stack_orders.parquet'); print(d.columns.tolist(), len(d)); print(d.head(4).to_string())
print(d.groupby(['sleeve','oc']).size() if 'oc' in d else d.iloc[:, -2:].value_counts().head(10))
print(d.groupby(d.columns[6])[d.columns[5]].describe().to_string())
