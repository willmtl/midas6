import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
rows = [(pd.Timestamp(m["date"]), p["etf"], p["ret"] - m["spy_ret"]) for m in M for p in m["picks"] if p.get("ret") is not None]   # skip unpriced picks (ret None)
d = pd.DataFrame(rows, columns=["date", "etf", "x"])
h = d.date < "2021-07-01"
t = pd.DataFrame({"n1": d[h].groupby("etf").x.size(), "x1": d[h].groupby("etf").x.mean(), "n2": d[~h].groupby("etf").x.size(), "x2": d[~h].groupby("etf").x.mean()})
print((t.assign(x1=t.x1 * 100, x2=t.x2 * 100)).round(2).sort_values("x1").to_string())
print(f"corr of sector means across halves {t.x1.corr(t.x2):+.2f}")
def book(drop):
    r = []
    for m in M:
        ps = [p for p in m["picks"] if p["etf"] not in drop and p.get("ret") is not None] or []
        w = np.array([p["weight"] for p in ps], float)
        r.append(m["exposure"] * float(np.dot(w / w.sum(), [p["ret"] for p in ps])) if len(ps) else 0.0)
    return pd.Series(r, [pd.Timestamp(m["date"]) for m in M])
worst = t[t.n1 >= 5].x1.nsmallest(3).index.tolist()
for nm, dr in (("all sectors", []), (f"drop worst1 {worst[:1]}", worst[:1]), (f"drop worst3 {worst}", worst)):
    x = book(dr)["2021-07-01":]; e = (1 + x).cumprod()
    print(f"  OOS 2021-07+ {nm:40s} {(e.iloc[-1] ** (12 / len(x)) - 1) * 100:6.1f} / {x.mean() / x.std() * 12 ** 0.5:.2f} / {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f}", flush=True)
