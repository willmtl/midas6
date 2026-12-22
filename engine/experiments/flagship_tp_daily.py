"""Flagship take-profit at daily resolution: each pick sold at the close of the first session closing >= +s since
formation and held in cash to month end (0.1% cost); daily book, flagship_dip_daily frame."""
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
for name, d, a in (("no tp", 0, 0), ("tp 12%", 0.12, 0), ("tp 15%", 0.15, 0), ("tp 20%", 0.20, 0), ("tp 25%", 0.25, 0), ("tp 30%", 0.30, 0), ("tp 40%", 0.40, 0), ("tp 50%", 0.50, 0)):
    eq, lvl = [], 1.0
    for dt, g in q.groupby("date"):
        idx = pd.bdate_range(pd.Timestamp(dt), pd.Timestamp(nd[dt]))
        book = pd.Series(1 - g.w.sum(), idx)
        for r in g.itertuples():
            v = val(r.p, d, a).reindex(idx).ffill().bfill() if r.p is not None else None
            if v is None or v.isna().any():   # flat, full month return booked on the last day
                v = pd.Series(1.0, idx); v.iloc[-1] = 1 + r.ret
            book += r.w * v
        if book.isna().any():
            print("nan month", dt, nd[dt], flush=True)
        eq.append(lvl * book.iloc[1:])
        lvl *= book.iloc[-1]
    e = pd.concat([pd.Series([1.0], [pd.Timestamp(q.date.min())])] + eq)   # 1.0 base at the first formation close: day one counts
    e = e[~e.index.duplicated(keep="last")]
    r = e.pct_change().dropna()
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        x = e[sl] if sl.start is None else e[e.index[e.index < sl.start][-1]:]   # from the prior close
        st = stats(x)
        out.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(252):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {name:14s} {' | '.join(out)}", flush=True)
print("[all | 2016-2020 | 2021+] cagr / daily sharpe / daily max dd")
