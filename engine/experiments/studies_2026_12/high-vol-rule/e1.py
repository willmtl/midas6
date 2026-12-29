from pf import *
import itertools
ET="SPY QQQ IWM MDY SMH XLF XLE XLK XLY XBI XRT KRE XHB SSO QLD UWM".split()
O={};C={}
for t in ET:
    b=rd(t).reindex(CAL); O[t]=b.o.values; C[t]=b.c.values
cl=D.drop_duplicates("d").set_index("d").cl7.reindex(CAL).fillna(0).values
pc=lambda a:np.r_[np.nan,a[:-1]]
# yesterday's close decides, trade at today's open; ret split into overnight (old holding) and intraday (new holding)
def leg(t): 
    if t=="bills": return RF,np.zeros(N)
    return np.nan_to_num(O[t]/pc(C[t])-1),np.nan_to_num(C[t]/O[t]-1)
def run(X,k,H,core,cost=.0005,sig=None):
    s=(cl>=k) if sig is None else sig; on=pd.Series(s.astype(float)).rolling(H,min_periods=1).max().shift().fillna(0).values>0
    if X not in("bills",): on&=np.isfinite(pc(C[X]))
    ct,trend=(core[:-3],True) if core.endswith("200") else (core,False)
    up=np.ones(N,bool)
    if trend: c=pd.Series(C[ct]); up=(c>c.rolling(200).mean()).shift(fill_value=False).values
    h=np.where(on,1,np.where(up,2,0)); L=[leg("bills"),leg(X),leg(ct if ct!="bills" else "bills")]
    p=np.r_[0,h[:-1]]; A=np.stack([l[0] for l in L]); B=np.stack([l[1] for l in L]); i=np.arange(N)
    r=(1+A[p,i])*(1+B[h,i])*(1-2*cost*(h!=p))-1
    return np.cumprod(1+r),on
if __name__=="__main__":
    R=[]
    for X,k,H,core in itertools.product(ET,(10,15,25,40),(5,10,21,42,63),("bills","SPY","SPY200","QQQ","QQQ200")):
        eq,on=run(X,k,H,core); R.append((X,k,H,core)+stats(eq,*TR)+stats(eq,*TE))
    R=pd.DataFrame(R,columns="X k H core c0 s0 dd0 c1 s1 dd1".split()); R.to_pickle("etf.pkl"); pd.set_option("display.width",200)
    print("baselines"); 
    for core in("SPY","SPY200","QQQ","QQQ200"): eq,_=run("SPY",1e9,5,core); print(core,np.round(stats(eq,*TR)+stats(eq,*TE),2))
    print(len(R)); print("top train"); print(R.sort_values("s0",ascending=False).head(15).round(2).to_string(index=False))
    print("best train per core"); print(R.loc[R.groupby("core").s0.idxmax()].round(2).to_string(index=False))
    print("medians by X, core SPY200"); print(R[R.core=="SPY200"].groupby("X")[["c0","s0","dd0","c1","s1","dd1"]].median().round(2).to_string())
    print("by k,H for QQQ/SPY200"); print(R[(R.core=="SPY200")&R.X.isin(["SPY","QQQ","IWM"])].groupby(["k","H"])[["c0","s0","c1","s1"]].mean().round(2).to_string())
    print("rank corr",R.groupby("core")[["s0","s1"]].apply(lambda g:g.s0.rank().corr(g.s1.rank())).round(2).to_dict())
