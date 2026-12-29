import numpy as np, pandas as pd
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')
fred=lambda i: pd.to_numeric(pd.read_csv(D+i+'.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce')
y=pd.read_csv(D+'yf.csv',index_col=0,parse_dates=True).loc[:'2026-12-24']
ndx=y['^NDX'].dropna(); idx=ndx.index
x=fred('NASDAQXNDX').dropna().reindex(idx).ffill()
r1=ndx.pct_change(); rt=x.pct_change(); r=r1.where(rt.isna()|(idx<=pd.Timestamp('1999-03-05')),rt).fillna(0)
ntr=(1+r).cumprod()
gap=pd.Series(idx,index=idx).diff().dt.days.fillna(1)
bill=fred('DTB3').dropna().reindex(idx,method='ffill')/100; ff=fred('DFF').dropna().reindex(idx,method='ffill')/100
rb=bill*gap/360
def sim(spread): return 3*r-2*(ff.shift(1).bfill()+spread)*gap/360-0.0084*gap/365
real=y['TQQQ'].pct_change()
bond=y['VBMFX'].reindex(idx).ffill().pct_change().fillna(0); agg=y['AGG'].reindex(idx).ffill().pct_change()
bond=agg.where(idx>pd.Timestamp('2003-10-01'),bond).fillna(0); bond=bond.where(idx>pd.Timestamp('1986-12-15'),rb)
m=real.notna()&(idx>pd.Timestamp('2010-02-12'))
ann=lambda s:(1+s).prod()**(252/len(s))-1
def make(spread=0.004): return sim(spread).where(~m,real)
qe=pd.Series(idx.to_period('Q'),index=idx); QE=(qe!=qe.shift(-1)).to_numpy(copy=True); QE[-1]=False
me=pd.Series(idx.to_period('M'),index=idx); ME=(me!=me.shift(-1)).to_numpy(copy=True); ME[-1]=False
we=pd.Series(idx.to_period('W-FRI'),index=idx); WE=(we!=we.shift(-1)).to_numpy(copy=True)
DEC=ME&(idx.month==12)
def band(weeks=39,b=.10,kind='ema',src=None):
    p=ntr if src is None else src; w=p[WE]; e=w.ewm(span=weeks,adjust=False).mean() if kind=='ema' else w.rolling(weeks).mean()
    s=[];on=True
    for a,c in zip(w.values,e.values):
        if on and a<c*(1-b): on=False
        elif not on and a>c: on=True
        s.append(on)
    return pd.Series(s,index=w.index).reindex(idx).ffill().fillna(True).astype(bool).values
def mom(months=12):
    p=ntr[ME]; b=(1+rb).cumprod()[ME]; s=(p/p.shift(months)>b/b.shift(months))|p.shift(months).isna()
    return s.reindex(idx).ffill().fillna(True).astype(bool).values
ON=np.ones(len(idx),bool)
def leg_run(sigs,T,start,end=None,lag=1,cost=.0005,g=.09,w0=.6,mode='9sig',rule30=True,spike=True,off=None,rebal=True,buycap=1.0):
    """list of on/off arrays -> equal legs, rebalanced each December. returns daily equity"""
    i0=idx.searchsorted(pd.Timestamp(start),side='right')-1; i1=len(idx) if end is None else idx.searchsorted(pd.Timestamp(end),side='right')
    t=T.values; b=bond.values; o=b if off is None else off.values
    n=len(sigs); tp=(1+T).cumprod().values
    S=[];B=[];tgt=[];st=[];skip=[0]*n
    for s in sigs:
        k=s[i0]; v=1/n; S.append(v*w0 if k else 0.);B.append(v-S[-1]);tgt.append(S[-1]);st.append(k)
    eq=np.empty(i1-i0);eq[0]=1
    for i in range(i0+1,i1):
        j=i-lag  # signal day; trades at close of i
        for k in range(n):
            S[k]*=1+t[i]; B[k]*=1+(b[i] if st[k] else o[i])
            want=sigs[k][j] if j>=i0 else st[k]; V=S[k]+B[k]; new=None
            if want!=st[k]:
                st[k]=want; new=V*w0 if want else 0.; skip[k]=0; tgt[k]=new
            elif st[k] and j>=i0 and QE[j]:
                if mode=='fixed': new=V*w0
                else:
                    goal=tgt[k]*(1+g); 
                    if rule30 and tp[j]<.7*tp[max(0,j-504):j+1].max(): skip[k]=2
                    if spike and S[k]>=2*tgt[k]: new=V*w0; skip[k]=0
                    elif S[k]>goal:
                        if skip[k]>0:
                            skip[k]-=1
                            if skip[k]==0: new=V*w0
                        else: new=goal
                    else: new=S[k]+min(goal-S[k],B[k]*buycap)
                    tgt[k]=S[k] if new is None else new
            if new is not None:
                c=abs(new-S[k])*cost; B[k]=V-new-c; S[k]=new
        if n>1 and rebal and DEC[i]:
            tot=sum(S)+sum(B)
            for k in range(n):
                f=tot/n/(S[k]+B[k]); S[k]*=f;B[k]*=f;tgt[k]*=f
        eq[i-i0]=sum(S)+sum(B)
    return pd.Series(eq,index=idx[i0:i1])
def hold(R,start,end=None):
    s=R.loc[pd.Timestamp(start):end].copy(); s.iloc[0]=0; return (1+s).cumprod()
def stats(e,a=None,z=None):
    e=e.loc[a:z]; q=e.pct_change().dropna(); yrs=(e.index[-1]-e.index[0]).days/365.25
    ex=q-rb.reindex(q.index); return dict(CAGR=100*((e.iloc[-1]/e.iloc[0])**(1/yrs)-1),DD=100*(e/e.cummax()-1).min(),Sh=ex.mean()/ex.std()*252**.5,mult=e.iloc[-1]/e.iloc[0])
