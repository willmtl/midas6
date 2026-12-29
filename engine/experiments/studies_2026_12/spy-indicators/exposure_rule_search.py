"""SPY exposure-rule search: choose on 1994-2009, judge on 2010-2026. Run download_prices.py first; prices go in DATA."""
DATA="/tmp/w"
import pandas as pd,numpy as np
pd.set_option("display.width",220,"display.max_columns",30)
def load(t):
    d=pd.read_pickle(f"{DATA}/{t}.pkl"); d.index=pd.to_datetime(d.index.strftime("%Y-%m-%d")); return d[:"2026-12-24"]
vix=load("VIX").Close; irx=load("IRX").Close
def psar(h,l,a0=.02,m=.2):
    n=len(h);up=np.ones(n,bool);s=np.zeros(n);s[0]=l[0];ep=h[0];a=a0;u=True
    for i in range(1,n):
        x=s[i-1]+a*(ep-s[i-1])
        if u:
            x=min(x,l[i-1],l[max(i-2,0)])
            if l[i]<x:u=False;x=ep;ep=l[i];a=a0
            elif h[i]>ep:ep=h[i];a=min(a+a0,m)
        else:
            x=max(x,h[i-1],h[max(i-2,0)])
            if h[i]>x:u=True;x=ep;ep=h[i];a=a0
            elif l[i]<ep:ep=l[i];a=min(a+a0,m)
        s[i]=x;up[i]=u
    return up
def feats(d):
    c,h,l=d.Close,d.High,d.Low
    mid=lambda n:(h.rolling(n).max()+l.rolling(n).min())/2
    A=((mid(9)+mid(26))/2).shift(26);B=mid(52).shift(26)
    lo=pd.concat([A,B],axis=1).min(axis=1,skipna=False)
    r=c.pct_change();rv=r.rolling(20).std()*252**.5
    v=vix.reindex(d.index).ffill()
    f={"death 50<200":(c.rolling(50).mean()<c.rolling(200).mean(),c.rolling(200).mean()),
     "below cloud":(c<lo,lo),"SAR down":(pd.Series(~psar(h.values,l.values),d.index),c),
     "ROC252<=0":(c.pct_change(252)<=0,c.shift(252)),
     "close<200d [Midas6]":(c<c.rolling(200).mean(),c.rolling(200).mean()),
     "close<50d":(c<c.rolling(50).mean(),c.rolling(50).mean()),
     "VIX>=23":(v>=23,v),"RV20>=18%":(rv>=.18,rv)}
    return {k:s.astype(float).where(w.notna()) for k,(s,w) in f.items()},r
COST=.0005; SPREAD=.01; LAG=2   # signal at close t, traded at close t+1, 5bp per unit turnover, borrow at T-bill+1%
def prep(t,usevix=True):
    d=load(t);c=d.Close;r=c.pct_change()
    mid=lambda n:(d.High.rolling(n).max()+d.Low.rolling(n).min())/2
    lo=np.minimum(((mid(9)+mid(26))/2).shift(26),mid(52).shift(26))
    rv={n:r.rolling(n).std()*252**.5 for n in(10,20,60)}
    v=vix.reindex(d.index).ffill() if usevix else rv[20]*100*1.25
    return dict(d=d,c=c,ar=d["Adj Close"].pct_change(),cash=irx.reindex(d.index).ffill()/25200,cloud=c<lo,ma=c<c.rolling(200).mean(),
      roc=c<c.shift(252),dx=c.rolling(50).mean()<c.rolling(200).mean(),rv=rv,v=v,ma200=c.rolling(200).mean())
def build(p):
    V={}
    cl,ma,v=p["cloud"],p["ma"],p["v"];pk=v<.88*v.rolling(10).max()
    trig={}
    for th in(20,23,26,30):
        hv=v>=th
        trig[f"all3 VIX{th}"]=cl&ma&hv;trig[f"2of3 VIX{th}"]=(cl.astype(int)+ma+hv)>=2
        trig[f"200d+VIX{th}"]=ma&hv;trig[f"cloud+VIX{th}"]=cl&hv;trig[f"VIX{th}"]=hv
    trig.update({"cloud":cl,"200d":ma,"cloud+200d":cl&ma,"deathx":p["dx"],"roc12":p["roc"],"deathx+200d":p["dx"]&ma,"roc12+200d":p["roc"]&ma})
    for k,s in list(trig.items()):
        for mod in("","|release on VIX fade","|5d hold"):
            q=s&~pk if "fade" in mod else (s.astype(float).rolling(5).max()>0) if mod else s
            for lo_ in(0,.25,.5):
                for hi in(1,1.25,1.5):V[f"{k}{mod}|{lo_}/{hi}"]=pd.Series(np.where(q,lo_,hi),p["c"].index).astype(float)
    for n in(10,20,60):
        for tg in(.10,.12,.15,.18,.20):
            for cap in(1,1.5,2):
                b=(tg/p["rv"][n]).clip(upper=cap);b=(b*10).round()/10
                V[f"voltgt{int(tg*100)} w{n} cap{cap}"]=b
                for g in("all3 VIX23","200d","deathx","roc12"):
                    for lo_ in(0,.5):V[f"voltgt{int(tg*100)} w{n} cap{cap} & {g}x{lo_}"]=b.where(~trig[g],b*lo_)
    return V
def rets(p,w,lag=LAG,cost=COST):
    w=w.shift(lag);return w*p["ar"]+(1-w)*p["cash"]-(w-1).clip(lower=0)*SPREAD/252-w.diff().abs()*cost
def stat(x,cash):
    x=x.dropna();e=(1+x).cumprod();return dict(cagr=e.iloc[-1]**(252/len(x))-1,sharpe=(x-cash).dropna().mean()/x.std()*252**.5,vol=x.std()*252**.5,maxdd=(e/e.cummax()-1).min())
if __name__=="__main__":
    p=prep("SPY");V=build(p);print(len(V),"variants")
    bh=pd.Series(1.,p["c"].index);R={k:rets(p,w) for k,w in V.items()};B=rets(p,bh)
    tr=lambda x:x["1994-04-11":"2009-12-31"];te=lambda x:x["2010-01-01":]
    T=pd.DataFrame({k:stat(tr(x),p["cash"]) for k,x in R.items()}).T;b=stat(tr(B),p["cash"]);print("TRAIN B&H",b)
    top=T.sort_values("sharpe",ascending=False);print(top.head(25).round(3))
    ok=T[T.maxdd>=b["maxdd"]].sort_values("cagr",ascending=False);print("top CAGR, dd no worse than B&H\n",ok.head(12).round(3))
    T.to_pickle(DATA+"/train.pkl")
    print("train families\n",T.assign(f=[k.split("|")[0].split(" w")[0] for k in T.index]).groupby("f").sharpe.median().sort_values(ascending=False).head(25))
    T=pd.read_pickle(DATA+"/train.pkl")
    best=lambda f:T[[f(k) for k in T.index]].sharpe.astype(float).idxmax()
    P=["deathx+200d|0/1","deathx+200d|0/1.5","voltgt20 w60 cap1 & deathxx0",best(lambda k:k.startswith("all3")),best(lambda k:k.startswith("voltgt") and "&" not in k),"all3 VIX23|0.5/1","200d|0.5/1"]
    print("PICKS",P)
    def rep(t,a,b,usevix=True,div=0,lag=LAG,cost=COST,show=True):
        p=prep(t,usevix);p["ar"]=p["ar"]+div/252;V=build(p);c=p["cash"]
        X={"B&H":rets(p,pd.Series(1.,p["c"].index)),"B&H 1.5x":rets(p,pd.Series(1.5,p["c"].index))}
        X.update({k:rets(p,V[k],lag,cost) for k in P})
        D=pd.DataFrame({k:stat(x[a:b],c) for k,x in X.items()}).T
        if show:print("\n",t,a,b,"lag",lag,"cost",cost);print(D.round(3))
        return p,V,X,D
    p,V,X,D=rep("SPY","2010-01-01","2026-12-24")
    rep("SPY","1994-04-11","2026-12-24");rep("SPY","2010-01-01","2026-12-24",lag=1);rep("SPY","2010-01-01","2026-12-24",cost=.0015)
    rep("GSPC","1961-01-01","1993-12-31",False,.037)
    S=[]
    for t in["QQQ","IWM","DIA","EFA","EEM","EWJ","EWG","EWU"]:
        _,_,_,d=rep(t,"2010-01-01","2026-12-24",show=False);d["t"]=t;S.append(d.assign(ds=d.sharpe-d.sharpe["B&H"],dc=d.cagr-d.cagr["B&H"]))
    S=pd.concat(S);print(S.set_index("t",append=True).sharpe.unstack().round(2));print(S.set_index("t",append=True).cagr.unstack().round(3))
    H=pd.DataFrame({k:stat(rets(p,w)["2010-01-01":],p["cash"]) for k,w in V.items()}).T
    j=T.sharpe.astype(float).rank().corr(H.sharpe.astype(float).rank());print("rank corr train/holdout",j,"holdout share beating B&H",(H.sharpe>D.sharpe["B&H"]).mean(),"train top25 share",(H.sharpe[T.sharpe.astype(float).nlargest(25).index]>D.sharpe["B&H"]).mean())
    print("HINDSIGHT best holdout\n",H.sort_values("sharpe",ascending=False).head(6).astype(float).round(3))
    print("both cagr & sharpe > B&H in both periods:");tb=stat(X["B&H"]["1994-04-11":"2009-12-31"],p["cash"]);m=(T.sharpe>tb["sharpe"])&(T.cagr>tb["cagr"])&(H.sharpe>D.sharpe["B&H"])&(H.cagr>D.cagr["B&H"])
    q=pd.concat([T[m].add_prefix("tr_"),H[m].add_prefix("ho_")],axis=1).astype(float);print(len(q));print(q.sort_values("tr_sharpe",ascending=False).head(12).round(3))
    rng=np.random.default_rng(1);c=p["cash"];ix=X["B&H"]["2010-01-01":].index;N=len(ix);sh=lambda z:z.mean()/z.std()*252**.5
    for k in P:
        a=(X[k]-c)[ix].values;b=(X["B&H"]-c)[ix].values;o=[]
        for _ in range(2000):
            ii=((rng.integers(0,N,N//60+1)[:,None]+np.arange(60))%N).ravel()[:N];o.append(sh(a[ii])-sh(b[ii]))
        print("boot dSharpe",k,np.percentile(o,[5,50,95]).round(2))
