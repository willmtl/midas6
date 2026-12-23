import pandas as pd, numpy as np
T = pd.read_pickle("clus3.pkl"); px = pd.read_pickle("clus_px.pkl")
def days_to_exit(r, tgt, mh):
    b = px[r.tk].dropna(); i = b.index.get_loc(r.d); e = b.Open.values[i+1]; h = b.High.values
    for j in range(i+1, min(i+mh+1, len(b))):
        if h[j] >= e*(1+tgt): return j - i
    return mh
def rep(name, G, tgt=.10, mh=63):
    col = f"x{int(tgt*100)}_{mh}"; G = G[G[col].notna()].copy()
    G["days"] = [days_to_exit(r, tgt, mh) for _, r in G.iterrows()]
    mm = G.groupby("m")[col].agg(["size", "mean", lambda x: (x > 0).mean()])
    w = lambda x: f"{100*(x[col]>0).mean():3.0f}% (n {len(x)})"
    print(f"\n### {name}, +{int(tgt*100)}% or {mh}d")
    print(f"  win {w(G)}  pre-2021 {w(G[G.era=='pre'])}  2021+ {w(G[G.era=='21+'])}  avg {G[col].mean():+.1f}  median days {G.days.median():.0f}  "
          f"per-day avg {G[col].sum()/G.days.sum():+.2f}%  losers avg {G[G[col]<=0][col].mean():+.1f} worst {G[col].min():+.1f}")
    print(f"  episodes (months) {len(mm)}: positive {(mm['mean']>0).sum()}, all-win months {(mm['<lambda_0>']==1).sum()}")
    print("  losing / weak months:", ", ".join(f"{m} {r['mean']:+.1f} ({int(r['size'])})" for m, r in mm[mm['<lambda_0>'] < .75].iterrows()))
    return G
A = T[(T.rule=="crash") & (T.clus >= 10)]
G = rep("crash rule (both lists) + cluster>=10", A)
rep("crash rule (both lists) + cluster>=10, +8%", A, .08)
rep("crash rule (both lists) + cluster>=10, +15%", A, .15)
rep("crash rule HV only + cluster>=10", A[A.u=="HV"]); rep("crash rule SP only + cluster>=10", A[A.u=="SP"])
rep("crash rule + cluster<10 (control)", T[(T.rule=="crash") & (T.clus < 10)])
rep("up-day rule (SP) + index RSI<25>=5%", T[(T.u=="SP")&(T.rule=="up")&(T.rsi25_sp>=.05)])
rep("up-day rule (SP) all", T[(T.u=="SP")&(T.rule=="up")])
