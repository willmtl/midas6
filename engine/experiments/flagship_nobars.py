"""Flagship picks with no price bars in the engine cache: how many, which years, conviction share, and do their
excess returns differ from picks with bars (would the A/D and cost tests be biased by dropping them)?"""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], spy=m["spy_ret"], conv=bool(x.get("conviction")),
                       w=x.get("weight", 1.0), dv=x.get("dvol_usd"), cap=x.get("mktcap_usd")) for m in M for x in m["picks"] if x.get("ret") is not None])
q["ex"] = q.ret - q.spy
ok = {}
for t in q.ticker.unique():
    try:
        ok[t] = len(prices(t, 2014)) > 0
    except Exception:
        ok[t] = False
q["bars"] = q.ticker.map(ok)
q["yr"] = q.date.str[:4]
print(f"{len(q)} picks, {int((~q.bars).sum())} without bars ({(~q.bars).mean():.1%}), tickers without bars {sum(not v for v in ok.values())}/{len(ok)}")
print("without-bars share by year:", (~q.bars).groupby(q.yr).mean().round(2).to_dict())
for lab, s in (("bars", q[q.bars]), ("no bars", q[~q.bars])):
    print(f"{lab}: n {len(s)} conv share {s.conv.mean():.2f} mean ex {s.ex.mean():.3f} median {s.ex.median():.3f} "
          f"median dvol ${s.dv.median()/1e6:.1f}M median cap ${s.cap.median()/1e6:.0f}M weight share {s.w.sum()/q.w.sum():.2f}")
a, b = q[~q.bars].ex, q[q.bars].ex
print(f"diff t {(a.mean()-b.mean())/np.sqrt(a.var()/len(a)+b.var()/len(b)):.2f}")
print("sample tickers without bars:", sorted(t for t, v in ok.items() if not v)[:30])
