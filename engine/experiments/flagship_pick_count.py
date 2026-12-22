import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
idx = [pd.Timestamp(m["date"]) for m in M]
n = pd.Series([len(m["picks"]) for m in M], idx)
r = pd.Series([m["exposure"] * m["basket_ret"] for m in M], idx)
x = pd.Series([m["exposure"] * (m["basket_ret"] - m["spy_ret"]) for m in M], idx)
h = r.index < "2021-07-01"
for lab, sel in (("first half", h), ("second half", ~h)):
    g = pd.DataFrame({"n": n[sel], "r": r[sel], "x": x[sel]}).groupby(pd.cut(n[sel], [0, 3, 5, 7, 99]))
    print(lab); print((g.agg(months=("r", "size"), ret=("r", "mean"), excess=("x", "mean"), sd=("r", "std")) * [1, 100, 100, 100]).round(2).to_string())
print(f"corr picks vs excess: first {n[h].corr(x[h]):+.2f}, second {n[~h].corr(x[~h]):+.2f}")
for nm, sc in (("as is", n * 0 + 1), ("half if picks<=3", np.where(n <= 3, 0.5, 1.0)), ("half if picks>=7", np.where(n >= 7, 0.5, 1.0)), ("1.3x if picks<=3", np.where(n <= 3, 1.3, 1.0)), ("1.5x if picks<=3", np.where(n <= 3, 1.5, 1.0)), ("1.1x always", n * 0 + 1.1)):
    y = (r * sc - (np.asarray(sc) - 1).clip(0) * 0.05 / 12)["2021-07-01":]; e = (1 + y).cumprod()
    print(f"  2021-07+ {nm:18s} {(e.iloc[-1] ** (12 / len(y)) - 1) * 100:6.1f} / {y.mean() / y.std() * 12 ** 0.5:.2f} / {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f}")
