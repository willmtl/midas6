"""Real NBBO half spreads (Polygon quotes, 15:50-16:00 ET on the trade day) vs the Abdi-Ranaldo estimate for the same
flagship pick trades, turnover-weighted. Checks whether the 0.38% cost per traded dollar holds against real quotes."""
import json
import os
import urllib.parse
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"]])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
W = q.pivot_table(index="date", columns="ticker", values="w", aggfunc="sum").fillna(0).sort_index()
dW = W.diff().abs()
dW.iloc[0] = W.iloc[0]


def nbbo_half(tk, day):
    a, b = (pd.Timestamp(f"{day} {t}", tz="America/New_York").value for t in ("15:50", "16:00"))
    p = urllib.parse.urlencode({"timestamp.gte": a, "timestamp.lt": b, "limit": 50000, "apiKey": os.environ["POLYGON_API_KEY"]})
    r = json.loads(data._get(f"https://api.polygon.io/v3/quotes/{tk}?{p}")).get("results") or []
    x = pd.DataFrame(r)
    if x.empty or "bid_price" not in x:
        return np.nan
    x = x[(x.bid_price > 0) & (x.ask_price > x.bid_price)]
    return ((x.ask_price - x.bid_price) / (x.ask_price + x.bid_price)).median() if len(x) else np.nan


rows = []
for tk in [c for c in W.columns if not c.endswith(".TO") and not c.endswith("_old")]:
    try:
        b = prices(tk, 2014)
    except Exception:
        continue
    if b.empty:
        continue
    c, eta = np.log(b.close), (np.log(b.high) + np.log(b.low)) / 2
    s2 = 4 * ((c - eta) * (c - eta.shift(-1)))
    for d, t in dW[tk][dW[tk] > 0].items():
        idx = b.index[b.index <= pd.Timestamp(d)]
        if len(idx) < 22 or idx[-1] < pd.Timestamp("2019-01-01"):
            continue
        try:
            qh = nbbo_half(tk, idx[-1].date())
        except Exception as e:
            qh = np.nan
        rows.append(dict(date=d, ticker=tk, turn=t, ar_half=np.sqrt(max(s2.loc[idx[-21:-1]].mean(), 0)) / 2, q_half=qh))
r = pd.DataFrame(rows)
print(f"{len(r)} trades 2019+, {r.q_half.notna().sum()} with quotes")
r = r.dropna(subset=["q_half"])
r["year"] = pd.to_datetime(r.date).dt.year
print(f"turnover-weighted half spread: quoted {np.average(r.q_half, weights=r.turn):.4f}, Abdi-Ranaldo {np.average(r.ar_half, weights=r.turn):.4f}")
print(f"median half spread: quoted {r.q_half.median():.4f}, Abdi-Ranaldo {r.ar_half.median():.4f}; rank corr {r.q_half.rank().corr(r.ar_half.rank()):.2f}")
print(f"quoted 90th pct {r.q_half.quantile(0.9):.4f}, max {r.q_half.max():.4f} ({r.loc[r.q_half.idxmax(), 'ticker']})")
print(r.groupby("year").apply(lambda g: pd.Series(dict(n=len(g), quoted=np.average(g.q_half, weights=g.turn), ar=np.average(g.ar_half, weights=g.turn)))).round(4).to_string())
