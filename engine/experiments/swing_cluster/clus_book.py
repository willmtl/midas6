"""Daily cluster-book stream for blending with the wheel: f = fraction of equity in cluster trades at the start of each day (incl. today's entries),
r = that book's return that day. Built inside a QQQ-base sim (switch funding), so f follows a realistic equity path."""
import pandas as pd, numpy as np
exec(open("clus_sharpe.py").read().split("def sim")[0])
def book(S, K, cap, tgt=.10, mh=63, cl=10):
    S = S[S.clus >= cl].sort_values(["d", "clus"]); sig = {d: g.tk.tolist() for d, g in S.groupby("d")}
    bc = px1["QQQ"].Close.reindex(days).ffill(); bo = px1["QQQ"].Open.reindex(days).ffill()
    units = 1.0 / bo.iloc[0]; pos, B, rows, prev_eq = {}, {}, [], 1.0
    for t, day in enumerate(days):
        base0 = 0.0; pnl = 0.0
        for tk in list(pos):
            p = pos[tk]; b = B[tk]
            if day not in b.index: base0 += p["val"]; continue
            i = b.index.get_loc(day)
            if i <= p["i0"]: base0 += p["val"]; continue
            base0 += p["val"]; done = True
            if b.High.iloc[i] >= p["e"]*(1+tgt): px = max(p["e"]*(1+tgt), b.Open.iloc[i])
            elif i - p["i0"] + 1 >= mh: px = b.Close.iloc[i]
            else: px = b.Close.iloc[i]; done = False
            nv = p["sh"]*px; pnl += nv - p["val"]; p["val"] = nv
            if done: units += nv / bc.iloc[t]; del pos[tk]
        if t > 0:
            for tk in sig.get(days[t-1], []):
                if len(pos) >= K or tk in pos: continue
                b = B.setdefault(tk, bars(tk))
                if day not in b.index: continue
                i = b.index.get_loc(day); e = b.Open.iloc[i]
                inpos = sum(q["val"] for q in pos.values()); eqnow = units*bo.iloc[t] + inpos
                amt = min(eqnow / K, cap*eqnow - inpos, units*bo.iloc[t])
                if amt <= eqnow*0.005: continue
                units -= amt / bo.iloc[t]; v = amt*b.Close.iloc[i]/e
                pos[tk] = dict(e=e, sh=amt/e, i0=i, val=v); base0 += amt; pnl += v - amt
        eq = units*bc.iloc[t] + sum(q["val"] for q in pos.values())
        rows.append((day, base0 / prev_eq if prev_eq else 0, pnl / base0 if base0 else 0.0)); prev_eq = eq
    return pd.DataFrame(rows, columns=["d", "f", "r"]).set_index("d")
ALL = pd.concat([A, C]); out = {}
for name, S in (("500", A), ("all", ALL)):
    for K, cap in ((10, 1.0), (10, .5), (20, .5)):
        b = book(S, K, cap); out[f"f_{name}_K{K}_c{int(cap*100)}"] = b.f; out[f"r_{name}_K{K}_c{int(cap*100)}"] = b.r
O = pd.DataFrame(out); O = O[O.index >= "2020-01-01"]; O.round(6).to_csv("cluster_sleeve.csv")
print(O.shape, O.filter(like="f_").max().round(3).to_dict())
# check: QQQ blended with the book reproduces the switch sim roughly
q = px1["QQQ"].Close.reindex(days).ffill().pct_change().fillna(0); q = q[q.index >= "2020-03-02"]
for v in ("500_K10_c100",):
    f, r = O[f"f_{v}"].reindex(q.index).fillna(0), O[f"r_{v}"].reindex(q.index).fillna(0)
    m = (1 + (1-f)*q + f*r).cumprod(); rr = m.pct_change().dropna()
    print(v, "QQQ blend 2020-03+:", round(100*(m.iloc[-1]**(252/len(m))-1),1), round(rr.mean()/rr.std()*np.sqrt(252),2), round(100*(m/m.cummax()-1).min(),1), "(switch sim: 31.0 / 0.97 / -45.2)")
