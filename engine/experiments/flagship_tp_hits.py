"""Flagship take-profit at daily resolution, hit list only (no book): picks whose close first reaches +40% since
formation before month end; gain = weight x (that close less 0.1% cost - the month-end close), all and by half."""
import json
import pandas as pd
from engine import data
from engine.metrics import stats

import numpy as np
from engine.experiments.auditor_scan import prices
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"], mae=x.get("mae")) for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
spyr = {m["date"]: m["spy_ret"] for m in M}
base = pd.Series({m["date"]: m["basket_ret"] for m in M})
q["spy"] = q.date.map(spyr).astype(float)

nd = {m["date"]: m["ndate"] for m in M}
P = {}
for tk in list(q.ticker.unique()) + []:
    try:
        P[tk] = prices(tk, 2014)[['adj_open', 'adj_low', 'adj_close']]
    except Exception:
        P[tk] = pd.DataFrame()


def path(c, d):
    a, b = pd.Timestamp(d), pd.Timestamp(nd[d])
    if c.empty or c.index[-1] < b or c.index[0] > a:
        return None
    x = c[c.index[c.index.searchsorted(a, "right") - 1]:b]
    return x / x.adj_close.iloc[0]


def val(p, s, _):
    v = p.adj_close.copy()
    if s:
        hit = v.iloc[1:] >= 1 + s
        if hit.any():
            i = hit.values.argmax() + 1
            v.iloc[i:] = v.iloc[i] * 0.999
    return v


q["p"] = [path(P[r.ticker], r.date) for r in q.itertuples()]
rows = []
for r in q.itertuples():
    if r.p is None:
        continue
    c = r.p.adj_close
    hit = c.iloc[1:] >= 1.4
    if hit.any():
        k = hit.values.argmax() + 1
        rows.append((r.date, r.ticker, round(r.w, 3), round(c.iloc[k] - 1, 3), round(c.iloc[-1] - 1, 3), round(r.w * (c.iloc[k] * 0.999 - c.iloc[-1]), 4)))
h = pd.DataFrame(rows, columns=["date", "tk", "w", "sold", "end", "gain"]).sort_values("gain")
print(f"tp 40% hits {len(h)}, gained {(h.gain > 0).sum()}, sum gain {h.gain.sum():.3f}, halves {h[h.date < '2021'].gain.sum():.3f} / {h[h.date >= '2021'].gain.sum():.3f}")
print(h.to_string(index=False))
