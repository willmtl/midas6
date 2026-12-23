"""Portfolio sim of the cluster rule: K equal slots (1/K of equity at entry), cash earns 0, entry next open, +10% limit or day-63 close, daily marks."""
import pandas as pd, numpy as np
A = pd.read_pickle("clus3.pkl"); A = A[(A.rule=="crash") & (A.vr >= 1.3)][["tk","d","clus"]].assign(u="500")
C = pd.read_pickle("clus_cap.pkl"); C = C[C.vr >= 1.3][["tk","d","clus"]].assign(u="midsmall")
P = {**{k: v for k, v in [(t, None) for t in []]}}
px1 = pd.read_pickle("clus_px.pkl"); px2 = pd.read_pickle("cap_px.pkl")
def bars(tk): return (px1[tk] if tk in px1.columns.get_level_values(0) else px2[tk]).dropna()
days = px1["SPY"].dropna().index; days = days[days >= "2008-01-01"]
def sim(S, K, tgt=.10, mh=63, cl=10):
    S = S[S.clus >= cl].sort_values(["d", "clus"]); sig = {d: g.tk.tolist() for d, g in S.groupby("d")}
    eq, cash, pos, out, ntr, wins = 1.0, 1.0, {}, [], 0, 0
    B = {}
    for t, day in enumerate(days):
        # mark/exit open positions
        for tk in list(pos):
            p = pos[tk]; b = B[tk]
            if day not in b.index: continue
            i = b.index.get_loc(day)
            if i <= p["i0"]: continue
            if b.High.iloc[i] >= p["e"]*(1+tgt): px = max(p["e"]*(1+tgt), b.Open.iloc[i]); done = True
            elif i - p["i0"] + 1 >= mh: px = b.Close.iloc[i]; done = True
            else: px = b.Close.iloc[i]; done = False
            p["val"] = p["sh"]*px
            if done: cash += p["val"]; ntr += 1; wins += px > p["e"]; del pos[tk]
        # entries: signals from the previous session, buy at today's open
        if t > 0:
            for tk in sig.get(days[t-1], []):
                if len(pos) >= K or tk in pos: continue
                b = B.setdefault(tk, bars(tk))
                if day not in b.index: continue
                i = b.index.get_loc(day); e = b.Open.iloc[i]
                eqnow = cash + sum(q["val"] for q in pos.values()); amt = min(eqnow / K, cash)
                if amt <= 0: continue
                cash -= amt; pos[tk] = dict(e=e, sh=amt/e, i0=i, val=amt*b.Close.iloc[i]/e)
                if b.High.iloc[i] >= e*(1+tgt) and False: pass
        out.append((day, cash + sum(q["val"] for q in pos.values()), len(pos)))
    E = pd.DataFrame(out, columns=["d", "val", "n"]).set_index("d"); r = E.val.pct_change().dropna()
    y = len(E) / 252; cagr = E.val.iloc[-1]**(1/y) - 1; sh = r.mean()/r.std()*np.sqrt(252); dd = (E.val/E.val.cummax()-1).min()
    inv = (E.n > 0).mean(); ri = r[(E.n.shift(1) > 0).reindex(r.index)]
    yr = E.val.resample("YE").last().pct_change().dropna()
    return dict(K=K, trades=ntr, win=100*wins/max(ntr,1), cagr=100*cagr, sharpe=sh, maxdd=100*dd, invested=100*inv,
                sharpe_when_in=ri.mean()/ri.std()*np.sqrt(252), worst_yr=100*yr.min(), pos_yrs=f"{(yr>0).sum()}/{len(yr)}"), E
R = []
for name, S in (("~500 names", A), ("~500 + mid + small", pd.concat([A, C]))):
    for K in (5, 10, 20):
        s, E = sim(S, K); s["universe"] = name; R.append(s)
        if name.startswith("~500 +") and K == 10: E.to_pickle("clus_equity.pkl")
spy = px1["SPY"].Close.dropna(); spy = spy[spy.index >= "2008-01-01"]; rs = spy.pct_change().dropna()
pd.set_option("display.width", 200); print(pd.DataFrame(R).round(2).to_string(index=False))
print(f"SPY same period: cagr {100*((spy.iloc[-1]/spy.iloc[0])**(252/len(spy))-1):.1f} sharpe {rs.mean()/rs.std()*np.sqrt(252):.2f} maxdd {100*(spy/spy.cummax()-1).min():.0f}")
