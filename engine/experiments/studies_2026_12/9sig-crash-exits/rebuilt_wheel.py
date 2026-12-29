"""Rebuilt QQQ wheel on Black-Scholes prices from VXN, 2001-2026, with and without the crash exits. Checked against the saved wheel 2020-26."""
import sys; from judge import new,TT,np,pd,bh
from math import log,sqrt,exp,erf
from bt import rb
N=lambda x:.5*(1+erf(x/sqrt(2)))
def bs(S,K,T,v,cp):
    if T<=0: return max(cp*(S-K),0)
    d=(log(S/K)+v*v*T/2)/(v*sqrt(T)); return cp*(S*N(cp*d)-K*N(cp*(d-v*sqrt(T))))
from statistics import NormalDist; Z=NormalDist().inv_cdf
vx=pd.read_csv('data/vxn.csv',index_col=0,parse_dates=True); vx=pd.to_numeric(vx.iloc[:,-1] if 'Close' not in vx else vx['Close'],errors='coerce').dropna(); vx.index=pd.to_datetime(vx.index).normalize()
ix=new.ix; ix=ix[(ix>=vx.index[0])&(ix<=vx.index[-1])]; p=new.p.reindex(ix).values; v=vx.reindex(ix).ffill().values/100; f=rb.reindex(ix).values
ema=new.p.ewm(span=50,adjust=False).mean().reindex(ix).values
def wheel(on,hair=.05,vm=1.0,wait=True):
    cash,sh,opt=1.,0.,None; eq=[]; stop=False
    for i in range(len(ix)):
        cash*=1+f[i]*(1 if cash>0 else 1); S=p[i]
        if opt:
            K,e,cp,q=opt
            if i>=e:
                if cp<0 and S<K: cash-=q*K; sh+=q
                elif cp>0 and S>K: cash+=q*K; sh-=q
                opt=None
        E=cash+sh*S-(opt[3]*bs(S,opt[0],max((ix[min(opt[1],len(ix)-1)]-ix[i]).days,0)/365,v[i]*vm,opt[2]) if opt else 0)
        g=on[i-1] if i else 1
        if g==0 and (sh>1e-12 or opt):    # exit on: flatten everything
            c=abs(sh*S)*.0005+(opt[3]*bs(S,opt[0],max((ix[min(opt[1],len(ix)-1)]-ix[i]).days,0)/365,v[i]*vm,opt[2])*hair if opt else 0); cash=E-c; sh=0; opt=None; E=cash
        if g and not opt and i<len(ix)-1:
            T=7/365; e=ix.searchsorted(ix[i]+pd.Timedelta(days=7),side='right')-1; e=max(e,i+1); s=v[i]*vm
            if sh<1e-12: K=S*exp(Z(.20)*s*sqrt(T)+s*s*T/2); K=min(K,S); q=E/K; pr=bs(S,K,T,s,-1); cash+=q*pr*(1-hair); opt=(K,e,-1,q)
            elif i and S<ema[i] and S<p[i-1]: q=sh; cash+=q*bs(S,S,T,s,1)*(1-hair); opt=(S,e,1,q)
        eq.append(E)
    return pd.Series(eq,ix)
def m(e,a,b):
    x=e.pct_change().loc[a:b].dropna(); g=(1+x).cumprod(); r=x-rb.reindex(x.index); return f"{100*(g.iloc[-1]**(252/len(x))-1):5.1f} {r.mean()/r.std()*252**.5:5.2f} {100*(g/g.cummax().clip(lower=1)-1).min():6.1f}"
P=[('2001-03-01','2009-12-31'),('2010-01-01','2020-02-28'),('2020-03-02','2026-12-18')]
T=TT[id(new)]; al=lambda x:pd.Series(x,new.ix).reindex(ix).values
rows={'wheel always':np.ones(len(ix)),'off in ema10 exit':al(T['ema10']),'off in ema5 exit':al(T['ema5']),'off in mom12 exit':al(T['mom'])}
print('P>',ix[0].date(),ix[-1].date(),'CAGR Sharpe worst:',P)
for hv in ((.05,1.0),(.05,1.1),(.10,.9)):
    print('P> haircut, vol multiple',hv)
    for n,o in rows.items(): 
        e=wheel(o,*hv); print(f'P> {n:20}',' | '.join(m(e,a,b) for a,b in P)); 
        if n=='wheel always' and hv==(.05,1.0): W0=e
sv=pd.read_csv(f'{sys.argv[1]}/backend/_wheel_equity.csv',index_col=0,parse_dates=True)['wheel']; sv.index=sv.index.normalize(); j=pd.concat([W0.pct_change(),sv.pct_change()],axis=1).dropna()
print('P> saved wheel',m(sv,*P[2]),'corr with rebuilt',round(j.corr().iloc[0,1],2)); q=bh(new,'2001-02-28','2026-12-24'); print('P> QQQ',' | '.join(m(q,a,b) for a,b in P))
