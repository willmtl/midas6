from an import *
D=pd.read_pickle("days2.pkl")
hv=D.vol>=.6; cr=(D.rs<25)&(D.rp>=25)&(D.dd<=-.5)
def mark(g):
    r=[]
    for t,d in zip(g.t,g.d):
        b=pd.read_pickle(f"px/{t}.pkl"); i=b.index.get_loc(d); f=b.iloc[i+1:i+64]
        if not len(f): continue
        e=f.o.iloc[0]; a=np.flatnonzero(f.h.values>=1.1*e); done=len(a)>0
        r.append((t,d,done,max(1.1*e,f.o.values[a[0]])/e-1 if done else f.c.iloc[-1]/e-1,f.l.min()/e-1,len(f),(a[0]+1) if done else len(f)))
    return pd.DataFrame(r,columns="t d hit r low avail k".split())
for lab,m in(("washout",D.cl7>=10),("lone",D.cl7<10)):
    g=cool(D[cr&hv&m]); g=g[g.d>="2026-09-20"]; x=mark(g)
    print(lab,"n",len(x),"hit",x.hit.sum(),"open",(~x.hit).sum(),"mean mark",round(100*x.r.mean(),1),"open mean",round(100*x.r[~x.hit].mean(),1))
    x["wk"]=x.d.dt.to_period("W").dt.start_time; print(x.groupby("wk").agg(n=("r","size"),hit=("hit","mean"),r=("r","mean")).round(2).to_string())
    if lab=="washout": print(x[~x.hit].sort_values("d").round(2).to_string())
# full 2021+ incl. marked open trades
g=cool(D[cr&hv&(D.cl7>=10)&(D.d>="2021")]); x=mark(g); print("2021+ washout incl. open:",len(x),"up",round(100*(x.r>0).mean(),1),"hit",round(100*x.hit.mean(),1),"mean",round(100*x.r.mean(),2),"losers",round(100*x.r[x.r<0].mean(),1), "low<-20% before exit n/a")
mm=x.groupby(x.d.dt.to_period("M")).r.mean(); print("months",len(mm),"pos",(mm>0).sum())
for lab,m in (("lone",D.cl7<10),):
    x=mark(cool(D[cr&hv&m&(D.d>="2021")])); print(lab,len(x),"up",round(100*(x.r>0).mean(),1),"hit",round(100*x.hit.mean(),1),"mean",round(100*x.r.mean(),2))
print(cool(D[(D.t=="UUUU")&cr&hv]).pipe(mark).round(3).to_string())
