import pandas as pd
from engine.experiments.event_study import DIMS, table
d = pd.read_csv("engine/reports/event_study/samples.csv")
for c in ("dom",):
    d[c] = d[c].astype(str)
rows = []
for col in DIMS:
    t = table(d, col)
    for b, r in t.iterrows():
        rows.append((col, str(b), int(r["put_bp n"]), r["put_bp mean"], r["put_bp win"], r["call_bp mean"], r["call_bp win"], r["stock_pct mean"]))
x = pd.DataFrame(rows, columns=["dim", "bucket", "n", "put", "pwin", "call", "cwin", "stock"])
pd.set_option("display.width", 200)
print(x.round(2).to_string(index=False))
