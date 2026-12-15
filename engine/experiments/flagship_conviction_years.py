"""Conviction (A/D divergence) vs normal flagship picks: excess return over SPY per pick-month by year, 2016+."""
import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ret=x["ret"], spy=m["spy_ret"], conv=bool(x.get("conviction"))) for m in M for x in m["picks"] if x.get("ret") is not None])
q["ex"] = q.ret - q.spy
q["year"] = pd.to_datetime(q.date).dt.year
t = q.groupby(["year", "conv"]).ex.agg(["size", "mean", "median"]).unstack()
print(t.round(3).to_string())
for per, s in (("2016-19", q.year < 2020), ("2020-22", (q.year >= 2020) & (q.year < 2023)), ("2023+", q.year >= 2023), ("all", q.year > 0)):
    g = q[s]
    a, b = g[g.conv].ex, g[~g.conv].ex
    d = a.mean() - b.mean()
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    print(f"{per}: conviction n {len(a)} mean {a.mean():.3f} median {a.median():.3f} | normal n {len(b)} mean {b.mean():.3f} median {b.median():.3f} | diff {d:.3f} t {d / se:.2f}")
