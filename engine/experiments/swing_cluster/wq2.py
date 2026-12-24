"""Final QQQ wheel on real chains, drop-aware: on washout days (>= 10 cluster BUY signals in 7 days, or VIX >= 25) sell bigger (lev) or
nearer (delta) puts; base days unchanged (0.20 delta, 1x). 5 start offsets averaged. argv: datadir repo"""
import sys, numpy as np, pandas as pd
DATA, REPO = sys.argv[1:3]; sys.argv = ["real.py", DATA, REPO, "none"]
src_ = open(f"{DATA}/real.py").read().replace("assert old in src\nns=WH.__dict__; ns['TAKE']=None; exec(src.replace(old,new),ns)", "ns=WH.__dict__; ns['TAKE']=None")
exec(src_)
O = pd.read_pickle("opt.pkl"); ns_ = pd.Series(O["nsig"], index=O["days"]).reindex(s).fillna(0); vx = pd.Series(O["vix"], index=O["days"]).reindex(s).ffill()
x = pd.read_csv("cluster_sleeve.csv", index_col=0, parse_dates=True).x_hedged_K20
tbs = pd.Series(O["tb"], index=O["days"])
sigs = {"cluster>=10": ns_.shift(1).fillna(0) >= 10, "VIX>=25": vx.shift(1) >= 25, "cluster>=10 or VIX>=25": (ns_.shift(1).fillna(0) >= 10) | (vx.shift(1) >= 25)}
def stats3(e):
    r = e.pct_change().dropna(); xs = r - tbs.reindex(r.index).fillna(0)
    return np.array([100*((e.iloc[-1]/e.iloc[0])**(252/len(r))-1), r.mean()/r.std()*np.sqrt(252), xs.mean()/xs.std()*np.sqrt(252), 100*(e/e.cummax()-1).min()])
def go(name, book=False, **k):
    res = []
    for j in range(5):
        e = run(None, j, **k)[0].reindex(s).ffill()
        if book: e = e.iloc[0] * (1 + e.pct_change().fillna(0) + x.reindex(s).fillna(0)).cumprod()
        res.append((stats3(e), stats3(e[:"2023-12-31"]), stats3(e["2023-12-29":])))
    a = np.mean([r[0] for r in res], 0); i = np.mean([r[1] for r in res], 0); o = np.mean([r[2] for r in res], 0)
    print(f"{name:52s} {a[0]:5.1f} / Sh {a[1]:.2f} / xs {a[2]:.2f} / dd {a[3]:6.1f} | IS {i[1]:.2f} | OOS {o[1]:.2f}", flush=True)
for k_, v in sigs.items(): print(k_, "days", int(v.sum()))
go("base wheel"); go("base wheel + book", True)
for sn, sg in sigs.items():
    for L in (1.25, 1.5):
        go(f"{sn}: lev {L}", lev=pd.Series(np.where(sg, L, 1.0), s))
    for D in (0.30, 0.40):
        go(f"{sn}: put delta {D}", pd_=pd.Series(np.where(sg, D, 0.20), s))
    go(f"{sn}: lev 1.25 + delta 0.30 + book", True, lev=pd.Series(np.where(sg, 1.25, 1.0), s), pd_=pd.Series(np.where(sg, .30, .20), s))
