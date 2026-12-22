import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
idx = [pd.Timestamp(m["date"]) for m in M]
r = pd.Series([m["exposure"] * m["basket_ret"] for m in M], idx)
sp = pd.Series([m["spy_ret"] for m in M], idx)
fp = r.shift(1)
ps = sp.shift(1)
h = r.index < "2021-07-01"
for lab, sel in (("first half", h), ("second half", ~h)):
    d = pd.DataFrame({"r": r, "q": pd.qcut(ps, 3, labels=["spy low", "spy mid", "spy high"])})[sel].dropna()
    print(lab, (d.groupby("q", observed=True).r.agg(["size", "mean"]) * [1, 100]).round(2).to_dict("index"))
print(f"corr prior spy vs flagship: first {ps[h].corr(r[h]):+.2f}, second {ps[~h].corr(r[~h]):+.2f}")
print(f"corr prior flagship vs flagship: first {fp[h].corr(r[h]):+.2f}, second {fp[~h].corr(r[~h]):+.2f}")
lo = ps < ps[h].quantile(1 / 3)
for nm, sc in (("as is", 1.0), ("1.3x after spy low tercile", np.where(lo, 1.3, 1.0)), ("0.7x after spy low tercile", np.where(lo, 0.7, 1.0))):
    y = (r * sc - np.clip(np.asarray(sc) - 1, 0, None) * 0.05 / 12)["2021-07-01":]; e = (1 + y).cumprod()
    print(f"  2021-07+ {nm:28s} {(e.iloc[-1] ** (12 / len(y)) - 1) * 100:6.1f} / {y.mean() / y.std() * 12 ** 0.5:.2f} / {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f}")
