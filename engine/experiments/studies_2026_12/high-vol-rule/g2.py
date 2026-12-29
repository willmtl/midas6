from pf import *; import pf,multiprocessing as mp
HVL=set(open("/home/user/willmtl/midas6/engine/experiments/swing_cluster/hivol_u.py").read().split('U = "')[1].split('"')[0].split())
def union(*n): return {i:sum((ENT[x].get(i,[]) for x in n),[]) for i in set().union(*[ENT[x] for x in n])}
ENT["panic25 vol + 4% vol pb"]=union("panic25 vol60+","4% vol60+ pullback"); ENT["panic10 vol + 4% vol pb"]=union("panic10 vol60+","4% vol60+ pullback")
P={"panic":("panic25 vol60+",.2,63,20,"SPY200"),"4%pb":("4% vol60+ pullback",.1,63,10,"SPY200")}
def w(eq): return tuple(np.round(stats(eq,*TR)+stats(eq,*TE),2))
def draw(a):
    k,mode,s,p=a; n,*r=P[k]; rng=np.random.default_rng(s)
    if mode=="placebo":
        E={}
        for i,L in ENT[n].items():
            pool=POOL[k].get(i-1,[]); 
            if len(pool): E[i]=[(0,t) for t in rng.choice(pool,min(len(set(L)),len(pool)),replace=False)]
        ENT["tmp%d"%s]=E; eq=sim("tmp%d"%s,*r,rng=rng)[0]
    else: eq=sim(n,*r,rng=rng,wipe=p)[0]
    return (k,mode,p)+stats(eq,*TR)+stats(eq,*TE)
el=D[hv]; days={i-1 for k in P for i in ENT[P[k][0]]}; el=el[el.d.map(POS).isin(days)]
POOL={"panic":{POS[d]:list(g.t) for d,g in el[el.dd<=-.5].groupby("d")},"4%pb":{POS[d]:list(g.t) for d,g in el[el.dd>-.5].groupby("d")}}
for v in list(POOL.values()):
    for L in v.values():
        for t in L:
            if t not in PX: b=rd(t).reindex(CAL); c=b.c.ffill(); PX[t]=(b.o.fillna(c).values,b.h.fillna(c).values,c.values)
if __name__=="__main__":
    print("cols: train cagr sharpe dd | test cagr sharpe dd"); s2=np.cumprod(1+np.where(UPT,np.r_[0,sc[1:]/sc[:-1]-1],RF)); print("SPY",w(SPY.c.values/sc[0])); print("SPY200",w(s2))
    for k,a in P.items():
        print("\n",k,a)
        for c in(0,.0025,.005,.01): print("cost/side",c,w(sim(*a,cost=c)[0]))
        n=a[0]; full=ENT[n]; ENT["x"]={i:[z for z in L if z[1] not in HVL] for i,L in full.items()}; print("without hand-picked list",w(sim("x",*a[1:])[0]))
        eq,ex,tr=sim(*a); y=np.array(CAL.year); print("by year",{int(q):(round(100*(eq[y==q][-1]/eq[np.flatnonzero(y==q)[0]-1]-1)),round(100*(sc[y==q][-1]/sc[np.flatnonzero(y==q)[0]-1]-1))) for q in range(2007,2027)})
        te=[t for t in tr if CAL[t[0]].year>=2021]; rr=np.array([t[3] for t in te]); print("test trades",len(rr),"win",round((rr>0).mean(),3),"mean",round(rr.mean(),4),"exposure",round(ex[y>=2021].mean(),3))
        i=np.flatnonzero((CAL>=TE[0])&(CAL<=TE[1])); r=eq[i]/eq[i-1]-1-RF[i]; m=sc[i]/sc[i-1]-1-RF[i]; m2=s2[i]/s2[i-1]-1-RF[i]
        rng=np.random.default_rng(0); B=63; sh=lambda x:x.mean()/x.std()*252**.5; d=[];e=[]
        for _ in range(3000):
            j=(rng.integers(0,len(i)-B,len(i)//B)[:,None]+np.arange(B)).ravel(); d.append(sh(r[j])-sh(m[j])); e.append(sh(r[j])-sh(m2[j]))
        print("bootstrap Sharpe minus SPY 5/50/95",np.percentile(d,[5,50,95]).round(2),"P<=0",round(np.mean(np.array(d)<=0),3),"| minus SPY200",np.percentile(e,[5,50,95]).round(2),round(np.mean(np.array(e)<=0),3))
    print("\ncombos (all exits, K10/20)"); 
    for n in("panic25 vol + 4% vol pb","panic10 vol + 4% vol pb"):
        for x in((.1,63),(.2,63)):
            for K in(10,20): print(n,x,K,w(sim(n,*x,K,"SPY200")[0]))
    J=[(k,"order",s,0) for k in P for s in range(60)]+[(k,"placebo",s,0) for k in P for s in range(200)]+[(k,"wipe",s,p) for k in P for p in(.02,.05,.1) for s in range(60)]
    with mp.Pool(4) as p: R=pd.DataFrame(p.map(draw,J,chunksize=16),columns="k mode p c0 s0 dd0 c1 s1 dd1".split())
    print(R.groupby(["k","mode","p"])[["c0","s0","c1","s1","dd1"]].quantile([.05,.5,.95]).unstack().round(2).to_string())
    G=pd.read_pickle("grid.pkl"); print("train/test rank corr",G.groupby("idle")[["s0","s1"]].apply(lambda g:g.s0.rank().corr(g.s1.rank())).round(2).to_dict(),"share beating SPY test Sharpe .65:",G.groupby("idle").s1.apply(lambda x:(x>.65).mean()).round(2).to_dict())
    print(G[G.sig.str.contains("vol60")&(G.idle=="SPY200")].groupby("sig")[["s0","s1"]].agg(["min","median","max"]).round(2).to_string())
