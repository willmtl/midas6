# (1) daily simple wheel 2011-04..2025-12 on real quotes; (2) 12-month strength rank among the same top-100 / next-200 list on the signal day
import io,contextlib,glob,pandas as pd,numpy as np
from core import CD,P,Q,cal,qc,qa,tb
mid=P.set_index(['d','x','k']).mid;mid=mid[~mid.index.duplicated()].to_dict()
i=cal.searchsorted(pd.Timestamp('2011-04-01'));end=cal.searchsorted(pd.Timestamp('2025-12-12'));eq=np.full(len(cal),np.nan);cash=1.;sh=0;put=None;K=None;eq[i]=1.;n=a=0
for t in range(i,end+1):
    if t>i: cash*=1+tb[t-1]; cash+=sh*(qa[t]/qa[t-1]*qc[t-1]-qc[t]) if sh else 0     # dividends to cash
    if put:
        x,k,u,m0=put;e=cal.searchsorted(x,side='right')-1
        if t>=e:
            if qc[t]<k: sh=u;cash-=u*k;K=k;a+=1
            put=None
        else: m0=mid.get((cal[t],x,k),max(k-qc[t],0));put=(x,k,u,m0)
    elif sh and qc[t]>=K: cash+=sh*qc[t]*.9999;sh=0
    if not put and not sh and cal[t] in CD and t<end:
        x,k,b=CD[cal[t]]
        if cal.searchsorted(x,side='right')-1>t: u=cash/k;cash+=u*(b-.0065);put=(x,k,u,b);n+=1
    eq[t]=cash+sh*qc[t]-(put[2]*put[3] if put else 0)
s=pd.Series(eq,cal).dropna();r=s.pct_change().dropna();y=(s.index[-1]-s.index[0]).days/365.25;print('simple wheel',s.index[0].date(),s.index[-1].date(),'CAGR %.1f Sharpe %.2f DD %.1f puts %d assigned %d'%((s.iloc[-1]**(1/y)-1)*100,r.mean()/r.std()*252**.5,(s/s.cummax()-1).min()*100,n,a));s.to_pickle('SW.pkl')
T=pd.read_pickle('M.pkl');H=pd.read_csv('sp/r/S&P 500 Historical Components.csv',parse_dates=['date']).set_index('date').tickers.str.replace('.','-').str.split(',').map(set).sort_index()
c={};v={}
for f in glob.glob('ax/*.pkl'):
    t=f[3:-4]
    if t in('GOOG','FOX','NWS'): continue
    d=pd.read_pickle(f);c[t]=d.a.reindex(cal);v[t]=(d.c*d.v).reindex(cal)
c=pd.DataFrame(c);v=pd.DataFrame(v);m=(c.shift(21)/c.shift(252)-1);g=v.groupby(v.index.year).mean().where(v.groupby(v.index.year).count()>150);U={}
for y in range(2010,2027):
    mem=H[H.index<=f'{y}-01-05'].iloc[-1];rk=g.loc[y-1,[t for t in g if t in mem]].rank(ascending=False);U[y]=(list(rk[rk<=100].index),list(rk[(rk>100)&(rk<=300)].index))
T['rs12']=[(lambda z:(z<z[t]).sum()/max(z.notna().sum()-1,1))(m.loc[d,U[d.year][0 if q=='top' else 1]]) for t,d,q in zip(T.t,T.sig,T.g)];T.to_pickle('M2.pkl');print(T.rs12.describe().round(2).to_dict())
c.ffill().to_pickle('PX.pkl')
