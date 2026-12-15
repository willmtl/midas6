"""Flagship picks hedged with a short of their own sector ETF (the pick's etf, its same-month etf_ret from all_sectors in
flagship_history), hedge ratio h = 0.25/0.5/1; also a SPY hedge for reference. Short ETF borrow and margin ignored.
Book = exposure x sum(w x (ret - h x etf_ret)). Monthly Sharpe."""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
rows = []
for m in M:
    er = {s["etf"]: s.get("etf_ret") for s in m["all_sectors"]}
    P = [x for x in m["picks"] if x.get("ret") is not None]
    W = sum(x["weight"] for x in P)
    for x in P:
        rows.append(dict(date=m["date"], w=x["weight"] / W * m["exposure"], ret=x["ret"], etf=er.get(x["etf"]), spy=m["spy_ret"]))
q = pd.DataFrame(rows)
print(f"picks {len(q)}, with etf_ret {q.etf.notna().sum()}; corr pick vs own etf {q.ret.corr(q.etf):+.2f}, vs SPY {q.ret.corr(q.spy):+.2f}")


def line(r):
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        st = stats((1 + r[sl]).cumprod())
        out.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    return " | ".join(out)


def book(h, col):
    z = (q.w * (q.ret - h * q[col].fillna(0))).groupby(q.date).sum()
    return z.set_axis(pd.to_datetime(z.index))


print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
print(f"  {'official':16s} {line(book(0, 'etf'))}")
for col in ("etf", "spy"):
    for h in (0.25, 0.5, 1):
        print(f"  {col} hedge {h:<5}  {line(book(h, col))}", flush=True)
