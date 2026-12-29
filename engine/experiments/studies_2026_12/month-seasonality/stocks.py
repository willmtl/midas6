"""Rule: at each month end buy the stocks whose NEXT calendar month was historically strongest (own past years only).
Choose on 1995-2012, judge on 2013-2026. 10 bp per side on turnover. Universe: today's S&P 1500 lists (survivors)."""
import glob,itertools,os,numpy as np,pandas as pd
B={"QQQ","SPY","^GSPC","^IXIC","^NDX","^IRX"}
M,Pn,DV,H52={}, {}, {}, {}
for f in glob.glob("px/*.pkl"):
    t=os.path.basename(f)[:-4]
    if t in B: continue
    d=pd.read_pickle(f); d=d[d.index>="1985"]
    if len(d)<300: continue
    g=d.index.to_period("M"); last=d.groupby(g)
    M[t]=last.a.last(); Pn[t]=d.a.shift(1).groupby(g).last(); DV[t]=(d.c*d.v).rolling(21).mean().groupby(g).last()
M,Pn,DV=[pd.DataFrame(x).sort_index() for x in(M,Pn,DV)]
M=M[M.index<"2026-12"];Pn=Pn.reindex(M.index);DV=DV.reindex(M.index)
R=M.pct_change(fill_method=None);N=R.shift(-1).clip(upper=3)
X=R.sub(R.median(axis=1),axis=0)
def lags(Z,L): return np.stack([Z.shift(12*k-1).values for k in range(1,L+1)])
q=pd.read_pickle("px/QQQ.pkl").a;q=q.groupby(q.index.to_period("M")).last().pct_change();rf=pd.read_pickle("px/^IRX.pkl").a;rf=(rf.groupby(rf.index.to_period("M")).last()/1200)
liq=(DV>=DV.quantile(.4,axis=1).values[:,None])   # most liquid 60% that month
mom=(Pn.shift(1)/Pn.shift(12)-1).rank(axis=1,pct=True)  # 12-2 momentum
import warnings;warnings.filterwarnings("ignore")
S={}
for L,mn in((5,5),(10,7),(20,10)):
    A=lags(X,L);n=np.isfinite(A).sum(0);ok=n>=mn;m=np.nanmean(A,0);s=np.nanstd(A,0,ddof=1)
    S["mean",L]=np.where(ok,m,np.nan);S["t",L]=np.where(ok,m/s*np.sqrt(n),np.nan);S["win",L]=np.where(ok,np.nanmean(A>0,0)+m/100,np.nan)
S={k:pd.DataFrame(v,M.index,M.columns) for k,v in S.items()}
def run(sig,top,only=None,rnd=False):
    e=liq&sig.notna()&N.notna();r=sig.where(e).rank(axis=1,ascending=False,method="first")
    w=(r<=top).astype(float);w=w.div(w.sum(1),axis=0).fillna(0)
    g=(w*N.fillna(0)).sum(1);drift=(w*(1+N.fillna(0)));drift=drift.div(drift.sum(1),axis=0).shift(1).fillna(0)
    out=g-(w-drift).abs().sum(1)*.001;out.index=out.index+1;return out[w.sum(1).values>0]
def ew(sig):
    e=liq&sig.notna()&N.notna();o=N.where(e).mean(axis=1);o.index=o.index+1;return o
def st(r,a,b):
    r=r[a:b].dropna();x=r-rf.reindex(r.index).fillna(0);eq=(1+r).cumprod()
    return (eq.iloc[-1]**(12/len(r))-1)*100,x.mean()/x.std()*12**.5,((eq/eq.cummax().clip(lower=1))-1).min()*100
if __name__=="__main__":
    print("coverage",{y:int((liq&S['mean',5].notna()).loc[f'{y}-06'].sum()) for y in(1995,2005,2015,2025)})
    rows=[]
    for (k,L),mo,top in itertools.product(S,(0,1),(20,50)):
        s=S[k,L]; s=s.rank(axis=1,pct=True)+mom if mo else s
        r=run(s,top);e=ew(s);ex=(r-e).dropna()
        f=lambda z:z.mean()/z.std()*len(z)**.5
        rows.append((k,L,"+mom" if mo else "",top,*st(r,"1995","2012"),f(ex["1995":"2012"]),*st(r,"2013","2026"),f(ex["2013":"2026"])))
    T=pd.DataFrame(rows,columns="sig yrs mom top cagr sh dd tEW cagr2 sh2 dd2 tEW2".split()).sort_values("sh",ascending=False).round(2);print(T.to_string(index=False))
    print("IS/OOS rank corr of tEW",T.tEW.rank().corr(T.tEW2.rank()))
    e=ew(S["mean",5]);print("EW universe",np.round(st(e,"1995","2012"),2),np.round(st(e,"2013","2026"),2))
    mm=run(mom.where(S["mean",5].notna()),50);print("momentum alone top50",np.round(st(mm,"1995","2012"),2),np.round(st(mm,"2013","2026"),2))
    print("QQQ 2000-2012",np.round(st(q,"2000","2012"),2),"2013+",np.round(st(q,"2013","2026-11"),2))
    r=run(S["mean",10],50);ex=(r-ew(S["mean",10])).dropna();j=ex[ex.index.month==1];print("Januaries only, excess vs EW: <=2012 %.2f%%  2013+ %.2f%%"%(j[:"2012"].mean()*100,j["2013":].mean()*100))
    # January winners in January, QQQ the rest
    h=q.copy();ja=r[r.index.month==1];h.loc[ja.index.intersection(h.index)]=ja-.002;print("Jan winners then QQQ",np.round(st(h,"2000","2012"),2),np.round(st(h,"2013","2026-11"),2))
