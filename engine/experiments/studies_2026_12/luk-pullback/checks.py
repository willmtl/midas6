"""Fidelity and robustness checks on study.py. usage: checks.py <dir of parquet batches>"""
import sys, glob, re, os, numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "study.py")).read().split("D = pd.concat")[0].replace("P, OUT = sys.argv[1], sys.argv[2]", "P = sys.argv[1]")
exec(src)
D = pd.concat([pd.read_parquet(x) for x in sorted(glob.glob(P + "/*.parquet"))]); D = D[D.date < "2026-12-28"]
F = []
for t, d in D.groupby("ticker"):
    if t in EXTRA: continue
    r = feats(t, d)
    if r is None: continue
    f, tr, c = r; dd = d.drop_duplicates("date").set_index("date"); m = dd.adjclose / dd.close
    o, cl = dd.open * m, dd.close * m
    for H in (5, 20): f[f"c{H}"] = cl.shift(-H) / cl - 1                      # entry at the signal close instead
    F.append(f[["t", "elig", "lead", "ur9", "ur21", "r63", "ext", "f5", "f10", "f20", "c5", "c20"]])
F = pd.concat(F).reset_index().rename(columns={"index": "date"}); F["rs"] = F.groupby("date").r63.rank(pct=True); top = F.rs >= .8
print("His 2026 longs: signal days Mar-Jun, 3m-strength rank, next 20 sessions from next open")
for t in ("DELL", "MRVL", "ARM", "GLW", "IONQ"):
    x = F[(F.t == t) & (F.ur9 | F.ur21) & F.date.between("2026-03-01", "2026-06-30")]
    print(t, "in data" if (F.t == t).any() else "MISSING", [(str(a.date())[5:], round(b, 2), round(c * 100, 1)) for a, b, c in zip(x.date, x.rs, x.f20)])
def tm(x): m = x.groupby([x.index.year, x.index.month]).mean(); return m.mean() / m.std() * len(m) ** .5
def ex(mask, ctrl, k):
    a = F[mask & F[k].notna()]; b = F[ctrl & ~mask & F[k].notna()].groupby("date")[k].mean(); x = (a.set_index("date")[k] - a.date.map(b).values).dropna()
    return x
print("\nEntry at the signal close (excess % vs top-20% leaders that day)")
for s in ("ur9", "ur21"):
    for k in ("c5", "c20"):
        x = ex(F[s] & top, F.lead & top, k); y = x[x.index.year >= 2021]
        print(s, k, "n", len(x), "exc %.2f t %.1f | OOS %.2f t %.1f" % (x.mean()*100, tm(x.groupby(level=0).mean()), y.mean()*100, tm(y.groupby(level=0).mean())))
print("\nExtension above the weekly 9 EMA, in average daily ranges: threshold sweep, next 5 / 10 sessions, excess % vs leaders; months = independent clusters")
for th in (6, 7, 8, 9, 10, 11, 12):
    for k in ("f5", "f10"):
        x = ex((F.ext >= th) & (F.r63 > 0), F.lead, k); y, z = x[x.index.year <= 2020], x[x.index.year >= 2021]
        first = x.reset_index().assign(t=F[(F.ext >= th) & (F.r63 > 0) & F[k].notna()].set_index("date").t.values if False else 0)
        print(th, k, "n", len(x), "months", x.index.to_period("M").nunique(), "exc %.2f med %.2f t %.1f | IS %.2f OOS %.2f | without best 5 months %.2f" % (x.mean()*100, x.median()*100, tm(x.groupby(level=0).mean()), y.mean()*100, z.mean()*100,
              (lambda g: x[~x.index.to_period("M").isin(g.nsmallest(5).index)].mean()*100)(x.groupby(x.index.to_period("M")).sum())))
