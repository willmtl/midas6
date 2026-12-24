import numpy as np, pandas as pd, engine.data as D
E = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", parse_dates=["filed"])
C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet"); R = C.pct_change(fill_method=None)
bad = ((R < -.45) | (R > .80)).values; Cv, spy, col = C.values, C["SPY"].values, {t: i for i, t in enumerate(C.columns)}
pos = C.index.searchsorted(E.filed)
def xr(t, a, h):
    i = col.get(t)
    if i is None or a + h >= len(C) or bad[a + 1:a + h + 1, i].any() or not Cv[a, i] > 0: return np.nan
    return Cv[a + h, i] / Cv[a, i] - spy[a + h] / spy[a]
E["day1"] = [xr(t, a, 1) for t, a in zip(E.ticker, pos)]
for h in (5, 21): E[f"y{h}"] = [xr(t, a + 1, h) for t, a in zip(E.ticker, pos)]
for c in ("day1", "y5", "y21"):
    print(f"== {c} ({'filing close -> next close' if c == 'day1' else 'entry next close, hold ' + c[1:]}) ==")
    for per, pm in (("IS", E.filed <= "2020-12-31"), ("OOS", E.filed > "2020-12-31")):
        for b, bm in (("size >= 10%", E.sz >= .1), ("size 5-10%", E.sz.between(.05, .1, inclusive="left")), ("size < 5%", E.sz < .05)):
            x = E.loc[pm & bm, c].dropna(); k = x.drop(x.nlargest(len(x) // 20).index)
            print(f"  {per:3s} {b:11s} n {len(x):4d} mean {x.mean():+.2%} med {x.median():+.2%} t {x.mean() / x.std() * len(x) ** .5:+.1f} | no top5% {k.mean():+.2%}")

# can the day-1 move be caught? open -> close of the session after the filing session (filings mostly after hours)
import os
G = {}
for d in sorted(set(C.index[np.minimum(pos + 1, len(C) - 1)])):
    f = D.ROOT / "grouped" / f"{d.date()}.parquet"
    if os.path.exists(f):
        G[d] = pd.read_parquet(f, columns=["ticker", "open", "close"]).set_index("ticker")
def oc(t, a):
    g = G.get(C.index[a]) if a < len(C) else None
    if g is None or t not in g.index or "SPY" not in g.index: return np.nan
    return g.close[t] / g.open[t] - g.close["SPY"] / g.open["SPY"]
def gap(t, a):
    g = G.get(C.index[a]) if a < len(C) else None
    i = col.get(t)
    if g is None or i is None or t not in g.index or not Cv[a - 1, i] > 0: return np.nan
    return g.open[t] / Cv[a - 1, i] - 1
E["oc"] = [oc(t, a + 1) for t, a in zip(E.ticker, pos)]
E["gap"] = [gap(t, a + 1) for t, a in zip(E.ticker, pos)]
for c in ("gap", "oc"):
    print(f"== {c} ({'filing close -> next open (raw)' if c == 'gap' else 'next open -> next close vs SPY'}) ==")
    for per, pm in (("IS", E.filed <= "2020-12-31"), ("OOS", E.filed > "2020-12-31")):
        for b, bm in (("size >= 10%", E.sz >= .1), ("size 5-10%", E.sz.between(.05, .1, inclusive="left")), ("size < 5%", E.sz < .05)):
            x = E.loc[pm & bm, c].dropna().clip(-.5, .5); k = x.drop(x.nlargest(len(x) // 20).index)
            print(f"  {per:3s} {b:11s} n {len(x):4d} mean {x.mean():+.2%} med {x.median():+.2%} t {x.mean() / x.std() * len(x) ** .5:+.1f} | no top5% {k.mean():+.2%}")

# robustness of the open -> close drift: size >= 5% vs < 5% within gap buckets, by year, net of 10 bp round trip
E["big"] = E.sz >= .05
E["gb"] = pd.cut(E.gap, [-1, -.02, .005, .03, 1], labels=["gap < -2%", "-2..+0.5%", "+0.5..+3%", "gap > +3%"])
print("\n== open -> close vs SPY by gap bucket (all years) ==")
print(E.dropna(subset=["oc"]).groupby(["gb", "big"], observed=True).oc.agg(["count", "mean", "median"]).round(4).to_string())
x = E[E.big].dropna(subset=["oc"]).assign(yr=lambda d: d.filed.dt.year)
print("\n== size >= 5%, by year: n, mean, median, hit ==")
print(x.groupby("yr").oc.agg(["count", "mean", "median", lambda s: (s > 0).mean()]).round(4).to_string())
net = x.oc - .001
for per, m in (("IS <=2020", x.filed <= "2020-12-31"), ("OOS 2021+", x.filed > "2020-12-31")):
    s = net[m]; k = s.drop(s.nlargest(len(s) // 20).index).drop(s.nsmallest(len(s) // 20).index)
    print(f"{per}: net mean {s.mean():+.2%} med {s.median():+.2%} trimmed 5/5 {k.mean():+.2%} t {s.mean() / s.std() * len(s) ** .5:+.1f} n {len(s)}")
E.to_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", index=False)

# cost and size sensitivity (size >= 5% events), open -> close vs SPY
x["mc"] = pd.cut(x.mcap, [0, 1e9, 5e9, 1e13], labels=["mcap < $1B", "$1-5B", "> $5B"])
for per, m in (("IS <=2020", x.filed <= "2020-12-31"), ("OOS 2021+", x.filed > "2020-12-31")):
    print(f"\n{per} by market cap (gross):")
    print(x[m].groupby("mc", observed=True).oc.agg(["count", "mean", "median", lambda s: (s > 0).mean()]).round(4).to_string())
    for c in (.002, .003):
        s = x[m].oc - c
        print(f"  cost {c:.1%} round trip: mean {s.mean():+.2%} med {s.median():+.2%} hit {(s > 0).mean():.0%}")
