import pandas as pd, numpy as np
T = pd.read_pickle("clus.pkl"); B = pd.read_pickle("breadth.pkl"); T = T[T.d >= "2008-01-01"]
ds = T.d.values
T["clus"] = [((ds <= d) & (ds > d - np.timedelta64(7, "D"))).sum() for d in ds]             # all signals, both lists, 7 days
for c in B: T[c] = B[c].reindex(T.d).values
T["era"] = np.where(T.d.dt.year >= 2021, "21+", "pre"); T["m"] = T.d.dt.to_period("M")
T.to_pickle("clus2.pkl")
def line(k, g, col="res"):
    g = g[g[col].notna()]
    if len(g) < 8: return f"{k:48s} n {len(g)}"
    w = lambda x: f"{100*(x[col]>0).mean():3.0f}%({len(x):3d})" if len(x) else "   -    "
    mm = g.groupby("m")[col].mean()
    return (f"{k:48s} n {len(g):4d} win {100*(g[col]>0).mean():3.0f}%  pre {w(g[g.era=='pre'])} 21+ {w(g[g.era=='21+'])}  avg {g[col].mean():+5.1f} "
            f"lose15 {100*(g[col]<=-15).mean():3.0f}%  months {len(mm)} pos {100*(mm>0).mean():3.0f}%")
V = T[T.vr >= 1.3]
for u in ("HV", "SP"):
  for rule in ("crash", "up"):
    G = V[(V.u==u)&(V.rule==rule)]
    print(f"\n=== {u} {rule} (vol>=1.3)")
    print(line("base", G))
    for lo in (3, 5, 10, 20, 30): print(line(f"cluster>={lo}", G[G.clus >= lo]))
    print(line("cluster<3", G[G.clus < 3]))
    for q in (.05, .10, .20): print(line(f"index names RSI<25 >= {q:.0%}", G[G.rsi25_sp >= q]))
    for q in (.15, .25, .40): print(line(f"HV names RSI<25 >= {q:.0%}", G[G.rsi25_hv >= q]))
