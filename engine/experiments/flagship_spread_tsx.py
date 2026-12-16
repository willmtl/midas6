"""TSX-only rerun via EODHD bars. Flagship picks: bid/ask spread estimated from daily high/low/close (Abdi-Ranaldo 2017, 21 sessions before the rebalance)
and dollar volume, weighted by each pick's turnover. Answers what cost per traded dollar the flagship realistically pays."""
import json
import numpy as np
import pandas as pd
from engine import data
import os, urllib.request


def prices(tk, start):
    """EODHD daily bars for the TSX picks Polygon lacks (prices in CAD; dollar volume in CAD)."""
    u = f"https://eodhd.com/api/eod/{tk}?api_token={os.environ['EODHD_API_KEY']}&fmt=json&from={start}-01-01"
    b = pd.DataFrame(json.load(urllib.request.urlopen(u, timeout=60)))
    return b.assign(date=pd.to_datetime(b.date)).set_index("date")[["high", "low", "close", "volume"]].astype(float)

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"]])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
W = q.pivot_table(index="date", columns="ticker", values="w", aggfunc="sum").fillna(0).sort_index()
dW = W.diff().abs()
dW.iloc[0] = W.iloc[0]
rows = []
for tk in [c for c in W.columns if c.endswith(".TO")]:
    try:
        b = prices(tk, 2014)
    except Exception:
        continue
    if b.empty:
        continue
    c, eta = np.log(b.close), (np.log(b.high) + np.log(b.low)) / 2
    s2 = 4 * ((c - eta) * (c - eta.shift(-1)))
    for d, t in dW[tk][dW[tk] > 0].items():
        win = b.index[b.index <= pd.Timestamp(d)][-22:-1]
        if len(win) < 15:
            continue
        sp = np.sqrt(max(s2.loc[win].mean(), 0))
        dv = (b.close * b.volume).loc[win].median()
        rows.append(dict(date=d, ticker=tk, turn=t, spread=sp, dvol=dv))
r = pd.DataFrame(rows)
r["year"] = pd.to_datetime(r.date).dt.year
print(f"{len(r)} pick trades, {r.ticker.nunique()} tickers, {r.date.nunique()} months")
print(f"spread median {r.spread.median():.4f}, mean {r.spread.mean():.4f}, turnover-weighted mean {np.average(r.spread, weights=r.turn):.4f}")
print(f"half spread (cost per traded dollar) turnover-weighted {np.average(r.spread, weights=r.turn) / 2:.4f}")
print(f"daily dollar volume median ${r.dvol.median() / 1e6:.1f}M, 10th pct ${r.dvol.quantile(0.1) / 1e6:.2f}M")
for cap in (300e3, 1e6):
    part = cap * 0.2 * r.turn / r.dvol
    print(f"flagship sleeve ${cap * 0.2 / 1e3:.0f}k: trade as % of day volume median {part.median():.3%}, 90th pct {part.quantile(0.9):.3%}")
print(r.groupby("year").apply(lambda g: pd.Series(dict(n=len(g), half_spread_tw=np.average(g.spread, weights=g.turn) / 2, dvol_med_m=g.dvol.median() / 1e6))).round(4).to_string())
