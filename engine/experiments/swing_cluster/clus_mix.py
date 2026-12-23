"""Never in cash: base asset (QQQ or SPY) holds all money not in a cluster trade. Cluster trade funded by selling base, proceeds go back to base.
Slot = 1/K of equity, total cluster exposure capped at `cap` of equity. 2008-2026 and 2021+."""
import pandas as pd, numpy as np
exec(open("clus_sharpe.py").read().split("def sim")[0])
def sim(S, K, base, cap=1.0, tgt=.10, mh=63, cl=10, stop=None):
    S = S[S.clus >= cl].sort_values(["d", "clus"]); sig = {d: g.tk.tolist() for d, g in S.groupby("d")}
    bc = px1[base].Close.reindex(days).ffill(); bo = px1[base].Open.reindex(days).ffill()
    units = 1.0 / bo.iloc[0]; pos, out, B = {}, [], {}
    for t, day in enumerate(days):
        for tk in list(pos):
            p = pos[tk]; b = B[tk]
            if day not in b.index: continue
            i = b.index.get_loc(day)
            if i <= p["i0"]: continue
            done = True
            if b.High.iloc[i] >= p["e"]*(1+tgt): px = max(p["e"]*(1+tgt), b.Open.iloc[i])
            elif stop and b.Low.iloc[i] <= p["e"]*(1-stop): px = min(p["e"]*(1-stop), b.Open.iloc[i])
            elif i - p["i0"] + 1 >= mh: px = b.Close.iloc[i]
            else: px = b.Close.iloc[i]; done = False
            p["val"] = p["sh"]*px
            if done: units += p["val"] / bc.iloc[t]; del pos[tk]
        if t > 0:
            for tk in sig.get(days[t-1], []):
                if len(pos) >= K or tk in pos: continue
                b = B.setdefault(tk, bars(tk))
                if day not in b.index: continue
                i = b.index.get_loc(day); e = b.Open.iloc[i]
                inpos = sum(q["val"] for q in pos.values()); eqnow = units*bo.iloc[t] + inpos
                amt = min(eqnow / K, cap*eqnow - inpos, units*bo.iloc[t])
                if amt <= eqnow*0.005: continue
                units -= amt / bo.iloc[t]; pos[tk] = dict(e=e, sh=amt/e, i0=i, val=amt*b.Close.iloc[i]/e)
        out.append((day, units*bc.iloc[t] + sum(q["val"] for q in pos.values()), sum(q["val"] for q in pos.values())))
    E = pd.DataFrame(out, columns=["d", "val", "inv"]).set_index("d")
    return E
def st(e):
    r = e.pct_change().dropna(); y = len(e)/252
    return f"{100*((e.iloc[-1]/e.iloc[0])**(1/y)-1):5.1f} / {r.mean()/r.std()*np.sqrt(252):.2f} / {100*(e/e.cummax()-1).min():6.1f}"
ALL = pd.concat([A, C])
for base in ("QQQ", "SPY"):
    bc = px1[base].Close.reindex(days).ffill()
    print(f"\n=== base {base}   [all 2008+ | 2021+]  cagr / sharpe / maxdd")
    print(f"{base+' alone':40s} {st(bc)} | {st(bc[bc.index>='2021-01-01'])}")
    for name, S in (("~500", A), ("all caps", ALL)):
        for K, cap in ((10, 1.0), (10, .5), (20, .5), (10, .3), (20, .3)):
            E = sim(S, K, base, cap); v = E.val
            print(f"{name:9s} K{K:<3d} cap {int(cap*100):3d}%  avg in trades {100*(E.inv/E.val).mean():4.1f}%  {st(v)} | {st(v[v.index>='2021-01-01'])}")
    E = sim(ALL, 10, base, .5, stop=.3); v = E.val; print(f"{'all caps K10 cap50% + 30% stop':40s} {st(v)} | {st(v[v.index>='2021-01-01'])}")
