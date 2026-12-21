import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
r = pd.Series([m["exposure"] * m["basket_ret"] for m in M], [pd.Timestamp(m["ndate"]) for m in M])
s = pd.Series([m["exposure"] * m["spy_ret"] for m in M], r.index)
x = r - s
g = x.groupby(r.index.month)
print("holding month (ndate month): n / mean flagship / mean excess vs SPY / t excess")
for k, v in g:
    print(f"  {k:2d}  {len(v):2d}  {r[r.index.month == k].mean() * 100:+6.1f}%  {v.mean() * 100:+6.1f}%  {v.mean() / v.std() * len(v) ** 0.5:+5.2f}")
half = r.index < "2021-07-01"
a, b = x[half].groupby(r.index[half].month).mean(), x[~half].groupby(r.index[~half].month).mean()
print(f"  corr of month means first vs second half {a.corr(b):+.2f}")
worst = a.nsmallest(2).index.tolist()
for nm, sk in (("always", []), (f"skip first-half worst {worst}", worst)):
    y = r[~half].where(~r.index[~half].month.isin(sk), 0)
    e = (1 + y).cumprod()
    print(f"  OOS 2021-07+ {nm:30s} {(e.iloc[-1] ** (12 / len(y)) - 1) * 100:6.1f} / {y.mean() / y.std() * 12 ** 0.5:.2f} / {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f}")
