"""When do per-stock patterns start or stop working, and why? Uses the events saved by per_stock_patterns.py (run it first).
1. Per stock x pattern, mean excess vs SPY by period. Does the edge change between periods more than chance?
   Chi-square of period means (3 df, 5% expected above 7.81; fat tails push it a bit higher).
2. Drivers across all stocks: event excess by tercile of each driver known at the event (beat rate of the last 8 reports,
   12m momentum vs SPY, 63d vol, annual EPS growth, E/P vs own 5y median).
3. Within a stock: when its driver changes between periods, does its edge change the same way? Correlation of period
   edge vs period driver, both demeaned per stock x pattern (n periods with >= 8 events).
All excess is vs the average stock for the same pattern and period.
Run: deck-stack exec backend -- python pattern_regimes.py
"""
import numpy as np
import pandas as pd

e = pd.read_pickle("dd_cache/.data/pattern_events.pkl")
# no overlapping trades per stock: events inside one crash share an outcome and would inflate the chi-square
H = {p: int(p.rsplit(" ", 1)[1].rstrip("d")) * 7 // 5 for p in e.pat.unique()}  # hold in calendar days
keep, last = [], {}
for k, r in e.sort_values("date").iterrows():
    if r.date >= last.get((r.t, r.pat), pd.Timestamp(0)):
        keep.append(k); last[(r.t, r.pat)] = r.date + pd.Timedelta(days=H[r.pat])
e = e.loc[keep]
e["period"] = pd.cut(e.date.dt.year, [1998, 2005, 2012, 2019, 2026], labels=["1999-05", "2006-12", "2013-19", "2020-26"])
# vs the average stock for the same pattern and period: a market-wide year (2009 rebounds) is not a stock's own edge
e["ex"] = e.ex - e.groupby(["pat", "period"], observed=True).ex.transform("mean")
DRV = ["beat8", "mom12", "vol63", "epsg", "epgap"]
tstat = lambda x: x.mean() / x.std() * len(x) ** .5

print("1. does a stock's edge change between periods more than chance?")
g = e.groupby(["pat", "t", "period"], observed=True).ex.agg(["size", "mean", "var"])
g = g[g["size"] >= 8]
chi = []
for (pat, t), x in g.groupby(level=[0, 1]):
    if len(x) == 4:
        m = np.average(x["mean"], weights=x["size"])
        chi.append((pat, t, (x["size"] * (x["mean"] - m) ** 2 / x["var"]).sum()))
chi = pd.DataFrame(chi, columns=["pat", "t", "chi2"])
print(chi.groupby("pat").chi2.agg(stocks="size", pct_above_95=lambda c: (c > 7.81).mean() * 100).round(0).to_string())

print("\n2. event excess vs SPY% by tercile of each driver (all stocks); t = high minus low")
for pat, q in e.groupby("pat"):
    print(f"\n{pat}")
    for d in DRV:
        x = q.dropna(subset=[d])
        b = pd.qcut(x[d], 3, labels=["low", "mid", "high"], duplicates="drop")
        m = x.groupby(b, observed=True).ex.mean()
        lo, hi = x.ex[b == "low"], x.ex[b == "high"]
        t = (hi.mean() - lo.mean()) / np.sqrt(hi.var() / len(hi) + lo.var() / len(lo))
        print(f"  {d:<7}" + "".join(f"{k} {v:6.2f}  " for k, v in m.items()) + f"t {t:5.1f}  n {len(x)}")

print("\n3. within a stock, period edge vs period driver (both demeaned per stock x pattern)")
p = e.groupby(["pat", "t", "period"], observed=True)[["ex"] + DRV].mean()
p = p[e.groupby(["pat", "t", "period"], observed=True).size() >= 8]
p = p - p.groupby(level=[0, 1]).transform("mean")
for pat, q in p.groupby(level=0):
    print(f"  {pat:<36}" + "".join(f"{d} {q.ex.corr(q[d]):5.2f}  " for d in DRV)
          + f"n {len(q)}  (|corr| > {2 / np.sqrt(len(q) - q.index.droplevel(2).nunique()):.2f} = 2 s.e.)")

print("\nMSFT by period: mean excess% (n) and drivers")
m = e[e.t == "MSFT"].groupby(["pat", "period"], observed=True).agg(n=("ex", "size"), ex=("ex", "mean"), **{d: (d, "mean") for d in DRV})
print(m.round(2).to_string())
