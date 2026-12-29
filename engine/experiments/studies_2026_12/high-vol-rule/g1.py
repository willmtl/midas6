from pf import *; import multiprocessing as mp,itertools
def f(a):
    n,(tp,H),K,idle=a; eq,ex,tr=sim(n,tp,H,K,idle); o=stats(eq,*TR)+stats(eq,*TE); y=np.array(CAL.year); s0=[t for t in tr if CAL[t[0]].year<2021]
    return (n,tp,H,K,idle)+o+(100*ex[y<2021].mean(),100*ex[y>=2021].mean(),len(s0),len(tr)-len(s0))
if __name__=="__main__":
    with mp.Pool(4) as p: R=p.map(f,list(itertools.product(ENT,EX,(5,10,20),("bills","SPY","SPY200"))),chunksize=8)
    R=pd.DataFrame(R,columns="sig tp H K idle c0 s0 dd0 c1 s1 dd1 ex0 ex1 n0 n1".split()); R.to_pickle("grid.pkl")
    pd.set_option("display.width",220); b=(SPY.c/SPY.c.iloc[0]).values; print("SPY",[np.round(stats(b,*p),2) for p in(TR,TE)]); s2=np.cumprod(1+np.where(UPT,np.r_[0,sc[1:]/sc[:-1]-1],RF)); print("SPY200",[np.round(stats(s2,*p),2) for p in(TR,TE)])
    print("variants",len(R))
    print("\nbest train Sharpe per signal x idle"); print(R.loc[R.groupby(["sig","idle"]).s0.idxmax()].round(2).to_string(index=False))
    print("\nmedians"); print(R.groupby(["sig","idle"])[["c0","s0","dd0","c1","s1","dd1","ex1"]].median().round(2).to_string())
    print("rank corr train/test Sharpe",R.groupby("idle").apply(lambda g:g.s0.corr(g.s1,method="spearman")).round(2).to_dict())
