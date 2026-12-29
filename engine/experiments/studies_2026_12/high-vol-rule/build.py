"""One row per candidate day (liquid name, >=20% below its 1y high close), with signal-day features and next-open outcomes."""
import sys,glob,os,numpy as np,pandas as pd
sys.path.insert(0,"/home/user/hv/lib"); from rule import rsi,div2,up,within
def rows(t,b):
    if len(b)<320: return None
    o,h,l,c,v=(b[x].values for x in"ohlcv"); C=pd.Series(c); n=len(c)
    ret=C.pct_change().values; s60=pd.Series(ret).rolling(60).std().shift().values
    vol=(pd.Series(ret).rolling(252,min_periods=200).std()*252**.5).values
    dd=c/C.rolling(252,min_periods=1).max().values-1; rs=rsi(C)
    vr=(pd.Series(v)/pd.Series(v).rolling(50).mean().shift()).values
    adv=(pd.Series(b.raw.values*v)).rolling(50).median().values
    d35,d30=div2(c,rs,35),div2(c,rs,30)
    hh=pd.DataFrame({k:pd.Series(h).shift(-k) for k in range(1,64)}).values; oo=pd.DataFrame({k:pd.Series(o).shift(-k) for k in range(1,64)}).values
    e=oo[:,0]
    def tp(g,H):
        tgt=(e*(1+g))[:,None]; hit=hh[:,:H]>=tgt; j=hit.argmax(1); a=hit.any(1); i=np.arange(n)
        x=np.where(a,np.maximum(e*(1+g),oo[i,j]),C.shift(-H).values); x[n-H:]=np.nan
        return x/e-1,np.where(a,j+1,H)
    r20,k20=tp(.2,21); r10,k10=tp(.1,63); r3s,k3s=tp(np.clip(4*s60,.1,.6),21)
    f=dict(t=t,d=b.index,ret=ret,s60=s60,vol=vol,dd=dd,rs=rs,rp=np.r_[np.nan,rs[:-1]],vr=vr,adv=adv,px=b.raw.values,cl=(c-l)/np.where(h>l,h-l,np.nan),
      dip35=within(d35,10),dip30=within(d30,10),up35=up(rs,35),up30=up(rs,30),low10=C.rolling(10).min().shift().values,c=c,
      ph=np.r_[np.nan,h[:-1]],s20=C.rolling(20).mean().values,s50=C.rolling(50).mean().values,off63=c/C.rolling(63).min().values-1,age=np.arange(n)/252,
      r20=r20,k20=k20,r10=r10,k10=k10,rv=r3s,kv=k3s,h21=C.shift(-21).values/e-1,h63=C.shift(-63).values/e-1,lo21=pd.DataFrame({k:pd.Series(l).shift(-k) for k in range(1,22)}).min(axis=1).values/e-1)
    # pullback entry (live sleeve): first close <= 97% of signal close within 10 sessions, buy next open, same +20%/21d
    pb=np.full(n,np.nan)
    cc=pd.DataFrame({k:C.shift(-k) for k in range(1,11)}).values<=(.97*c)[:,None]
    a=cc.any(1); j=np.arange(n)+cc.argmax(1)+1; ok=a&(j<n); pb[ok]=r20[j[ok]]
    f["pb"]=pb
    d=pd.DataFrame(f); return d[(d.dd<=-.2)&(d.adv>=1e7)&(d.px>=2)&d.vol.notna()&(np.abs(d.ret)<1.5)]
if __name__=="__main__":
    out=[]
    for f in sorted(glob.glob("px/*.pkl")):
        t=os.path.basename(f)[:-4]
        if t in("QQQ","SPY","IWM","^VIX","URA","URNM","REMX"):continue
        r=rows(t,pd.read_pickle(f))
        if r is not None and len(r): out.append(r)
    D=pd.concat(out,ignore_index=True); D.to_pickle("days.pkl"); print(D.shape,D.t.nunique())
