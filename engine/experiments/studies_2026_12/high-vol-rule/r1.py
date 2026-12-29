from uni import *; import multiprocessing as mp
VOLA={(t,POS[d]):v for t,d,v in zip(X.t[cr|r4],X.d[cr|r4],X.vol[cr|r4])}
s10=(SPY.c>SPY.c.rolling(10).mean()).values
def wait(E,H=15):   # after the signal, wait up to 15 sessions for SPY to close back above its 10-day average, buy the next open
    O={}
    for i,L in E.items():
        j=next((j for j in range(i-1,min(i-1+H,N-1)) if s10[j]),None)
        if j is not None: O.setdefault(j+1,[]).extend(L)
    return O
for n,s,pb in(("panic10",cr&(X.cl7>=10),0),("panic25",cr&(X.cl7>=25),0),("4%pb",r4,1)): SIG[n]=(X[s&X.mem],pb); ENT[n]=entries(n); ENT[n+" wait"]=wait(ENT[n])
for a in("panic10","panic25"): 
    for w in(""," wait"): ENT[a+w+" + 4%pb"]={i:ENT[a+w].get(i,[])+ENT["4%pb"].get(i,[]) for i in set(ENT[a+w])|set(ENT["4%pb"])}
def simr(name,tp,H,K,mx,vs,idle,cost=.0025):
    E=ENT[name]; cash=1.; pos={}; eq=np.ones(N)
    for i in range(1,N):
        h1=idle=="SPY" or(idle=="SPY200" and UPT[i]); h0=idle=="SPY" or(idle=="SPY200" and UPT[i-1])
        cash*=(1+(ON[i] if h0 else RF[i]))*(1-.0005*(h1!=h0))
        for rs,t in sorted(set(E.get(i,[]))):
            v=next((VOLA[(t,q)] for q in range(i-1,i-28,-1) if (t,q) in VOLA),.6); sz=min(eq[i-1]/K*(min(1.5,.5/v) if vs else 1),cash)
            if len(pos)>=mx or t in pos or sz<.1*eq[i-1]/K or not PX[t][0][i]>0: continue
            cash-=sz; pos[t]=[sz*(1-cost)/PX[t][0][i],PX[t][0][i],i]
        cash*=1+(IN[i] if h1 else 0); val=0
        for t in list(pos):
            sh,e,i0=pos[t]; o,h,c=(x[i] for x in PX[t]); x=max(e*(1+tp),o) if tp and h>=e*(1+tp) else c if i-i0>=H-1 else None
            if x is None: val+=sh*c
            else: cash+=sh*x*(1-cost); del pos[t]
        eq[i]=cash+val
    return eq
CF=[(n,tp,H,K,mx,vs,idle) for n in ENT if n in("panic10","panic25","panic10 wait","panic25 wait","4%pb","4%pb wait") or "+ 4%pb" in n and n.split(" ")[0] in("panic10","panic25") for tp,H in EX for K,mx in((10,10),(10,5),(20,20),(20,10),(20,5)) for vs in(0,1) for idle in("SPY200","SPY")]
def f(a): return simr(*a)
if __name__=="__main__":
    pd.set_option("display.width",210)
    with mp.Pool(4) as p: E=np.array(p.map(f,CF,chunksize=8))
    R=pd.DataFrame([a+stats(e,*TR)+stats(e,*TE) for a,e in zip(CF,E)],columns="sig tp H K mx vs idle c0 s0 dd0 c1 s1 dd1".split()); R.to_pickle("risk.pkl")
    print(len(R),"top train"); print(R.sort_values("s0",ascending=False).head(10).round(2).to_string(index=False))
    print("pick per signal"); print(R.loc[R.groupby("sig").s0.idxmax()].round(2).to_string(index=False))
    for k in("sig","mx","vs"): print(R[R.idle=="SPY200"].groupby(k)[["c0","s0","dd0","c1","s1","dd1"]].median().round(2).to_string())
    r=np.zeros_like(E); r[:,1:]=E[:,1:]/E[:,:-1]-1; y=np.array(CAL.year); st=np.flatnonzero(CAL>="2006-06-01")[0]; sh=lambda x:x.mean(-1)/(x.std(-1)+1e-12)*252**.5
    W=(("2012-01-01","2020-12-31"),TE,("2012-01-01",TE[1]))
    for top in(1,10,40):
        w=np.zeros(N)
        for q in range(2012,2027):
            past=np.arange(st,np.flatnonzero(y==q)[0]); j=np.argsort(-sh(r[:,past]-RF[past]))[:top]; w[y==q]=r[j][:,y==q].mean(0)
        eq=np.cumprod(1+w); print("walk-forward top",top,[np.round(stats(eq,*p),2) for p in W])
    print("SPY",[np.round(stats(sc/sc[0],*p),2) for p in W])
    b=R.s0.idxmax(); i=np.flatnonzero((CAL>=TE[0])&(CAL<=TE[1])); x=r[b][i]-RF[i]; m=sc[i]/sc[i-1]-1-RF[i]; rng=np.random.default_rng(0); d=[]
    for _ in range(3000): j=(rng.integers(0,len(i)-63,len(i)//63)[:,None]+np.arange(63)).ravel(); d.append(sh(x[j])-sh(m[j]))
    print("best train vs SPY test Sharpe diff",np.percentile(d,[5,50,95]).round(2),"P<=0",np.mean(np.array(d)<=0).round(3))
    # old picks on the earlier broad list, with SPY/T-bill switching now traded at the open and charged
    for a in(("panic25 vol60+",.2,63,20),("4% vol60+ pullback",.1,63,10)): q=sim(*a,"SPY200")[0]; print("earlier pick, corrected",a[0],np.round(stats(q,*TR)+stats(q,*TE),2))
