"""Flagship picks each hedged with a short of their own sector ETF (pick field etf), h x weight x exposure, 0.5%/yr short
cost, vs the IWM hedge of flagship_beta_hedge. Monthly frame from 2016-12 (index bars start 2016-12-19); picks whose ETF
has no bars stay unhedged."""
import json

import numpy as np
import pandas as pd

from engine import data
from engine.experiments.auditor_scan import prices
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None and m["date"] >= "2016-12-01"]
q = pd.DataFrame([dict(date=m["date"], nd=m["ndate"], etf=x["etf"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"]])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})
off = pd.Series({m["date"]: m["exposure"] for m in M})
C = {}
for e in list(q.etf.unique()) + ["IWM"]:
    try:
        C[e] = prices(e, 2014).adj_close
    except Exception:
        pass
mr = lambda e, d, n: C[e].asof(pd.Timestamp(n)) / C[e].asof(pd.Timestamp(d)) - 1 if e in C else np.nan
q["er"] = [mr(r.etf, r.date, r.nd) for r in q.itertuples()]
print(f"etfs {sorted(q.etf.unique())}, picks {len(q)}, hedgeable {q.er.notna().sum()}", flush=True)
sec = (q.w * (q.er.fillna(0) + 0.005 / 12)).groupby(q.date).sum()
iwm = pd.Series({m["date"]: mr("IWM", m["date"], m["ndate"]) for m in M}) * off + off * 0.005 / 12
print(f"corr basket/sector-hedge {base.corr(sec):.2f}, basket/IWM {base.corr(iwm):.2f}", flush=True)


def show(nm, r):
    e = (1 + r).cumprod()
    e.index = pd.to_datetime(e.index)
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        x = e[sl]
        rr = r[e.index.isin(x.index)]
        st = stats(x)
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:18s} {' | '.join(out)}", flush=True)


show("no hedge", base)
for h in (0.25, 0.5, 0.75, 1.0):
    show(f"sector h {h}", base - h * sec)
    show(f"IWM h {h}", base - h * iwm)
print("[2016-12+ | to 2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
