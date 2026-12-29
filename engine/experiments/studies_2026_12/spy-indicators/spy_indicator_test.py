import pandas as pd,numpy as np
pd.set_option("display.width",220,"display.max_columns",30)
def load(t):
    d=pd.read_pickle(f"/tmp/w/{t}.pkl"); d.index=pd.to_datetime(d.index.strftime("%Y-%m-%d")); return d[:"2026-12-24"]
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
for t in ["SPY","QQQ"]:
    d=load(t);c=d.Close;S,r=feats(d);n=int(round(len(d)*.01))+(t=="SPY")
    worst=r.nsmallest(86 if t=="SPY" else n).index;best=r.nlargest(len(worst)).index
    fwd=c.shift(-21)/c-1; mn=c[::-1].rolling(21).min()[::-1].shift(-1)/c-1
    frv=r[::-1].rolling(21).std()[::-1].shift(-1)*252**.5*100
    v=vix.reindex(d.index).ffill()
    print("\n=====",t,len(d),"worst cut",r[worst].max(),"up1m",(fwd.dropna()>0).mean())
    out=[]
    for k,s in S.items():
        p=s.shift(1);on=s==1;off=s==0
        out.append(dict(k=k,days=s.mean(),worst_same=(s[worst]==1).mean(),worst_prior=(p[worst]==1).mean(),best_prior=(p[best]==1).mean(),
         up1m_on=(fwd[on].dropna()>0).mean(),up1m_off=(fwd[off].dropna()>0).mean(),avg_on=fwd[on].mean(),avg_off=fwd[off].mean(),
         dd5_on=(mn[on].dropna()<-.05).mean(),dd5_off=(mn[off].dropna()<-.05).mean(),vix_less_rv_on=(v-frv)[on].mean(),vix_less_rv_off=(v-frv)[off].mean()))
    print(pd.DataFrame(out).set_index("k").round(3))
    a,b=S["below cloud"],S["close<200d [Midas6]"];pa,pb=a.shift(1),b.shift(1)
    w=pd.Series(False,d.index);w[worst]=True
    print("prior-day cloud x 200d: n, worst, crash/1000d")
    for x in(0,1):
        for y in(0,1):
            m=(pa==x)&(pb==y);print(" cloud",x," <200d",y,m.sum(),w[m].sum(),round(1000*w[m].mean(),1), "dd5",round((mn[(a==x)&(b==y)]<-.05).mean(),3))
    ar=d["Adj Close"].pct_change();cash=(irx.reindex(d.index).ffill()/100/252)
    def st(w_,a0,b0):
        w_=w_[a0:b0];x=(w_*ar+(1-w_)*cash-w_.diff().abs().fillna(0)*.0002)[a0:b0].dropna();e=(1+x).cumprod();ex=x-cash
        return dict(cagr=e.iloc[-1]**(252/len(x))-1,vol=x.std()*252**.5,sharpe=ex.mean()/x.std()*252**.5,maxdd=(e/e.cummax()-1).min(),avgexp=w_.mean(),turn=w_.diff().abs().sum()/len(x)*252)
    rv=r.rolling(20).std()*252**.5
    W={"buy&hold":pd.Series(1.,d.index)}
    for k,s in S.items():W[k+" half"]=(1-.5*s).shift(1)
    for k in["below cloud","close<200d [Midas6]"]:W[k+" cash"]=(1-S[k]).shift(1)
    W["vol target 15% cap1"]=(.15/rv).clip(upper=1).shift(1)
    s0=str(d.index[300].date())
    for a0,b0 in[(s0,"2026-12-24"),(s0,"2009-12-31"),("2010-01-01","2026-12-24")]:
        print(a0,b0);print(pd.DataFrame({k:st(x,a0,b0) for k,x in W.items()}).T.round(3))
    if t=="SPY":
        L,H=d.Low.rolling(14).min(),d.High.rolling(14).max();k=(100*(c-L)/(H-L)).rolling(3).mean()
        x=(k>20)&(k.shift(1)<=20);u=c>c.rolling(200).mean()
        for nm,m in[("all",x),("above",x&u),("below",x&~u&c.rolling(200).mean().notna()),("ANY day above200",u),("ANY day below200",(c<c.rolling(200).mean()))]:
            f=fwd[m].dropna();print("stoch",nm,len(f),round((f>0).mean(),3),round(f.mean(),4))
        print("SAR flips",int((S["SAR down"].diff().abs()==1).sum()))
        pv=c>c.shift(1).rolling(252).max();nh=np.where(pv)[0];first=[i for j,i in enumerate(nh) if j==0 or i-nh[j-1]>=20]
        f=fwd.iloc[first].dropna();print("breakouts",len(first),(f>0).mean(),f.mean())
        print("last states",{k:s.iloc[-1] for k,s in S.items()},"close",c.iloc[-1],"200d",c.rolling(200).mean().iloc[-1],"VIX",v.iloc[-1])
        # block bootstrap of Sharpe diff cloud half vs 200d half
        rng=np.random.default_rng(0);idx=d.index[300:]
        X={k:(W[k]*ar+(1-W[k])*cash-W[k].diff().abs()*.0002-cash)[idx].values for k in["buy&hold","below cloud half","close<200d [Midas6] half"]}
        N=len(idx);sh=lambda z:z.mean()/z.std()*252**.5
        D=[]
        for _ in range(2000):
            st0=rng.integers(0,N,N//60+1);ii=((st0[:,None]+np.arange(60))%N).ravel()[:N]
            q={k:sh(z[ii]) for k,z in X.items()};D.append((q["below cloud half"]-q["buy&hold"],q["below cloud half"]-q["close<200d [Midas6] half"]))
        print("boot 5/50/95: cloud-B&H, cloud-200d",np.percentile(D,[5,50,95],axis=0).round(3).T)
