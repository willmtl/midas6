"""Win rate vs target / max hold, for base and cluster filters. Exit: first intraday high >= target (fill max(target, open)), else close at max hold."""
import pandas as pd, numpy as np
T = pd.read_pickle("clus2.pkl"); px = pd.read_pickle("clus_px.pkl"); T = T[T.vr >= 1.3].copy()
import os
H = {}
for tgt in (.05, .08, .10, .15, .20):
    for mh in (21, 42, 63):
        H[(tgt, mh)] = []
for _, r in ([] if os.path.exists("clus3.pkl") else T.iterrows()):
    b = px[r.tk].dropna(); i = b.index.get_loc(r.d); o, h, c = b.Open.values, b.High.values, b.Close.values
    e = o[i+1] if i+1 < len(b) else np.nan
    for (tgt, mh), L in H.items():
        if i + mh + 1 > len(b): L.append(np.nan); continue
        xp = c[i+mh]
        for j in range(i+1, i+mh+1):
            if h[j] >= e*(1+tgt): xp = max(e*(1+tgt), o[j]); break
        L.append(100*(xp/e-1))
if os.path.exists("clus3.pkl"): T = pd.read_pickle("clus3.pkl")
else:
    for k, L in H.items(): T[f"x{int(k[0]*100)}_{k[1]}"] = L
    T.to_pickle("clus3.pkl")
F = {"all": pd.Series(True, index=T.index), "cluster>=10": T.clus >= 10, "cluster>=20": T.clus >= 20, "index RSI<25>=5%": T.rsi25_sp >= .05}
for grp, G0 in (("HV crash", T[(T.u=="HV")&(T.rule=="crash")]), ("SP up (large caps 4% day)", T[(T.u=="SP")&(T.rule=="up")]), ("SP crash", T[(T.u=="SP")&(T.rule=="crash")]), ("HV up", T[(T.u=="HV")&(T.rule=="up")])):
    print(f"\n=== {grp}: win% (avg) per target x max hold")
    for fn, fm in F.items():
        G = G0[fm.reindex(G0.index)]
        cells = []
        for (tgt, mh) in H:
            x = G[f"x{int(tgt*100)}_{mh}"].dropna()
            if len(x): cells.append(f"{int(tgt*100):2d}%/{mh}d {100*(x>0).mean():3.0f}% ({x.mean():+4.1f})")
        print(f" {fn} n {len(G)}"); [print("   " + "  ".join(cells[i:i+3])) for i in range(0, len(cells), 3)]
