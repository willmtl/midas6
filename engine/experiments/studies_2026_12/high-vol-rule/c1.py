from uni import *; import multiprocessing as mp
S={"panic10":(cr&(X.cl7>=10),0),"panic15":(cr&(X.cl7>=15),0),"panic25":(cr&(X.cl7>=25),0),"4%":(r4,0),"4%pb":(r4,1),"4%pb vol>=1.3x":(r4&(X.vr>=1.3),1),"4%pb vol40+":(r4&(X.vol>=.4),1)}
for n,(s,pb) in S.items(): SIG[n]=(X[s&X.mem],pb); ENT[n]=entries(n)
mg=lambda *n:{i:sum((ENT[x].get(i,[]) for x in n),[]) for i in set().union(*[ENT[x] for x in n])}
for p in("panic10","panic15","panic25"): ENT[p+" + 4%pb"]=mg(p,"4%pb")
NM=list(S)+[p+" + 4%pb" for p in("panic10","panic15","panic25")]
CF=list(itertools.product(NM,EX,(5,10,20),("bills","SPY200","SPY")))
def f(a):
    n,(tp,H),K,idle=a; q=sim(n,tp,H,K,idle); return q[0],len(q[2]),q[1][CAL>="2021"].mean()
if __name__=="__main__":
    pd.set_option("display.width",210)
    with mp.Pool(4) as p: Z=p.map(f,CF,chunksize=8)
    E=np.array([z[0] for z in Z]); np.save("combo.npy",E)
    R=pd.DataFrame([(n,tp,H,K,i)+stats(e,*TR)+stats(e,*TE)+(z[1],z[2]) for (n,(tp,H),K,i),e,z in zip(CF,E,Z)],columns="sig tp H K idle c0 s0 dd0 c1 s1 dd1 n ex1".split()); R.to_pickle("combo.pkl")
    b=sc/sc[0]; print("SPY",np.round(stats(b,*TR)+stats(b,*TE),2)); ENT["none"]={}; e2=sim("none",None,21,5,"SPY200")[0]; print("SPY200",np.round(stats(e2,*TR)+stats(e2,*TE),2))
    print("top train of",len(R)); print(R.sort_values("s0",ascending=False).head(8).round(2).to_string(index=False))
    print("train pick per signal"); print(R.loc[R.groupby("sig").s0.idxmax()].round(2).to_string(index=False))
    print(R.groupby(["sig","idle"])[["c0","s0","c1","s1","dd1"]].median().round(2).to_string())
    print("rank corr",round(R.s0.rank().corr(R.s1.rank()),2),"beat SPY test",(R.s1>.65).groupby(R.idle).mean().round(2).to_dict())
    # yearly walk-forward: pick best past Sharpe among all configs, trade next year
    r=np.zeros_like(E); r[:,1:]=E[:,1:]/E[:,:-1]-1; y=np.array(CAL.year); st=np.flatnonzero(CAL>="2006-06-01")[0]
    sh=lambda x:(x.mean(-1)/(x.std(-1)+1e-12))*252**.5
    for top in(1,10,40):
        w=np.zeros(N); pk=[]
        for q in range(2012,2027):
            past=np.arange(st,np.flatnonzero(y==q)[0]); s=sh(r[:,past]-RF[past]); j=np.argsort(-s)[:top]; w[y==q]=r[j][:,y==q].mean(0); pk.append((q,)+CF[j[0]])
        eq=np.cumprod(1+w); print("walk-forward top",top,[np.round(stats(eq,*p),2) for p in(("2012-01-01","2020-12-31"),TE,("2012-01-01",TE[1]))])
        if top==1: print(pk)
    print("SPY",[np.round(stats(b,*p),2) for p in(("2012-01-01","2020-12-31"),TE,("2012-01-01",TE[1]))])
