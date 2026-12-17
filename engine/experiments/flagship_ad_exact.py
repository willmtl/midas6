"""Exact flagship conviction rule (month-end 3-month A/D change > 0 and 3-month price return < 0), rebuilt with raw vs
split-adjusted closes: which matches the stored conviction flag, and does either flag predict excess return?"""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], spy=m["spy_ret"], conv=bool(x.get("conviction"))) for m in M for x in m["picks"] if x.get("ret") is not None])
q["ex"] = q.ret - q.spy
cache, fr, fa = {}, [], []
for r in q.itertuples():
    if r.ticker not in cache:
        try:
            b = prices(r.ticker, 2014)
            clv = ((b.close - b.low) - (b.high - b.close)) / (b.high - b.low).replace(0, np.nan)
            cache[r.ticker] = pd.DataFrame(dict(adl=(clv.fillna(0) * b.volume).cumsum(), c=b.close, a=b.adj_close)).resample("ME").last()
        except Exception:
            cache[r.ticker] = pd.DataFrame()
    m = cache[r.ticker]
    m = m[m.index <= pd.Timestamp(r.date) + pd.offsets.MonthEnd(0)].tail(4) if not m.empty else m
    if len(m) < 4:
        fr.append(np.nan); fa.append(np.nan); continue
    up = m.adl.iloc[-1] > m.adl.iloc[0]
    fr.append(float(up and m.c.iloc[-1] < m.c.iloc[0])); fa.append(float(up and m.a.iloc[-1] < m.a.iloc[0]))
q["fr"], q["fa"] = fr, fa
q = q.dropna(subset=["fr"])
print(f"{len(q)} picks with bars, {int(q.conv.sum())} conviction, raw vs adj flags differ on {int((q.fr != q.fa).sum())}")
for k, lab in (("fr", "raw close"), ("fa", "adj close")):
    f = q[k] == 1
    print(f"{lab}: flag on conviction {f[q.conv].mean():.2f}, on normal {f[~q.conv].mean():.2f}, agreement {(f == q.conv).mean():.3f}")
    for per, s in (("all", q), ("2023+", q[q.date >= "2023-01-01"])):
        a, b = s[s[k] == 1].ex, s[s[k] == 0].ex
        t = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
        print(f"  {per}: flagged n {len(a)} mean ex {a.mean():.3f} median {a.median():.3f} | rest n {len(b)} mean {b.mean():.3f} median {b.median():.3f} | diff t {t:.2f}")
