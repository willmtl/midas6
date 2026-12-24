#!/usr/bin/env python3
"""BUYBACK WINDOW (goal: "explore it until you find a way to trade it").
Companies may not buy back stock in the blackout before earnings; the window reopens a day or two after the report.
Test: do heavy-buyback stocks beat SPY after earnings (window open) more than light-buyback stocks, and more than in
their own pre-earnings blackout stretch?
Buyback intensity: point-in-time panel row (_bb/buyback_panel.csv, latest formation date <= report date):
pb = buyback cash last CY / mcap, ns = YoY share change. Prices: Polygon whole-market grouped days (2017+).
Event: react day r = report day if BeforeMarket else next session; entry close r (+lag), exit close r+lag+H.
Blackout contrast: close r-21 to close r-1. Excess = stock - SPY. IS 2017-2023, OOS 2024+.
shortcut: grouped days are split-adjusted as of each day's fetch; a window with a daily move < -45% or > +80% is dropped
(split artifacts; drops a few real crashes too, equally in every group).
Run: deck-stack exec backend -- python -u buyback_window.py"""
import glob, os

import numpy as np, pandas as pd

E = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache")
D = os.path.join(E, "backend/bb")
d = pd.read_csv(os.path.join(D, "buyback_panel.csv"), parse_dates=["fd"])
d = d[d.fd >= "2016-06"]
d["pbq"] = d.groupby("fd").pb.transform(lambda v: pd.qcut(v.rank(method="first"), 5, labels=False) + 1)
tick = set(d.t) | {"SPY"}

cp = os.path.join(D, "grouped_close.parquet")
if os.path.exists(cp):
    C = pd.read_parquet(cp)
else:
    parts = []
    for f in sorted(glob.glob(os.path.join(E, "grouped", "*.parquet"))):
        g = pd.read_parquet(f, columns=["ticker", "close"])
        if len(g) < 3000:   # holiday stub file
            continue
        g = g[g.ticker.isin(tick)]
        parts.append(g.set_index("ticker").close.rename(pd.Timestamp(os.path.basename(f)[:10])))
    C = pd.DataFrame(parts).sort_index()
    C.to_parquet(cp)
R = C.pct_change(fill_method=None)
bad = (R < -.45) | (R > .80)
days = C.index
print(f"prices: {len(days)} sessions {days[0].date()}..{days[-1].date()}, {C.shape[1]} tickers")

ev = []
for t in sorted(tick - {"SPY"}):
    fs = sorted(glob.glob(os.path.join(E, "earnings", f"{t}_eps_*.parquet")))
    if not fs or t not in C:
        continue
    e = pd.read_parquet(fs[-1])
    e["t"] = t
    ev.append(e[["t", "report_date", "when"]])
ev = pd.concat(ev)
ev["report_date"] = pd.to_datetime(ev.report_date)
ev = ev[(ev.report_date > days[25]) & (ev.report_date < days[-2])].drop_duplicates(["t", "report_date"])
pos = days.searchsorted(ev.report_date)   # first session >= report date
ev["r"] = np.where(ev["when"].eq("BeforeMarket") & days[np.minimum(pos, len(days) - 1)].isin(ev.report_date), pos, pos + 1)
ev = ev[ev.r < len(days)]
# point-in-time buyback row: latest formation date <= report date
ev = pd.merge_asof(ev.sort_values("report_date"), d.sort_values("fd")[["fd", "t", "pb", "pbq", "ns", "mcap"]],
                   left_on="report_date", right_on="fd", by="t", direction="backward", tolerance=pd.Timedelta("120D")).dropna(subset=["fd"])
print(f"events with a buyback row: {len(ev)}")

Cv, Bv, spy = C.values, bad.values, C["SPY"].values
col = {t: i for i, t in enumerate(C.columns)}


def ret(ti, a, b):
    if a < 0 or b >= len(days) or Bv[a + 1:b + 1, ti].any():
        return np.nan
    return Cv[b, ti] / Cv[a, ti] - spy[b] / spy[a] if Cv[a, ti] > 0 else np.nan


ti = ev.t.map(col).values
rr = ev.r.values.astype(int)
ev["pre"] = [ret(i, r - 21, r - 1) for i, r in zip(ti, rr)]
for lag in (0, 1):
    for H in (5, 10, 20, 40):
        ev[f"x{lag}_{H}"] = [ret(i, r + lag, r + lag + H) for i, r in zip(ti, rr)]

GR = {"pb top quintile": ev.pbq == 5, "pb quintile 4": ev.pbq == 4, "pb bottom 2 quintiles": ev.pbq <= 2,
      "shrink < -2%": ev.ns < -.02, "dilute > +2%": ev.ns > .02, "all": ev.pbq > 0}
PER = {"IS 17-23": ev.report_date < "2024", "OOS 24+": ev.report_date >= "2024"}


def s(x):
    x = x.dropna()
    if len(x) < 30:
        return "n<30"
    k = x.drop(x.nlargest(len(x) // 20).index)
    return (f"n {len(x):5d} mean {x.mean():+.2%} med {x.median():+.2%} t {x.mean() / x.std() * len(x) ** .5:+.1f} "
            f"hit {(x > 0).mean():.0%} | no top5% {k.mean():+.2%}")


for c in ["pre"] + [f"x{l}_{h}" for l in (0, 1) for h in (5, 10, 20, 40)]:
    print(f"\n== {c} (excess vs SPY) ==")
    for pn, pm in PER.items():
        for gn, gm in GR.items():
            print(f"  {pn:8s} {gn:22s} {s(ev.loc[pm & gm, c])}")
        hi, lo = ev.loc[pm & GR["pb top quintile"], c].dropna(), ev.loc[pm & GR["pb bottom 2 quintiles"], c].dropna()
        print(f"  {pn:8s} top - bottom2: {hi.mean() - lo.mean():+.2%} (t {(hi.mean() - lo.mean()) / np.sqrt(hi.var() / len(hi) + lo.var() / len(lo)):+.1f})")
ev.to_csv(os.path.join(D, "window_events.csv"), index=False)
