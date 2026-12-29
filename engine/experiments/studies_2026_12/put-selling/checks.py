"""Robustness of the held-out winner. Run after puts_bt.py. Slippage is charged on the entry day."""
import numpy as np,pandas as pd
z=pd.read_pickle('/tmp/puts/res.pkl');RR,TR,rf,D=[z[k] for k in('RR','TR','rf','D')];Y=D.year.values;m=Y>=2020;N=len(D)
def s(R,m=m):
    x=R[m]-rf[m];e=np.cumprod(1+R[m]);return dict(cagr=round(100*(e[-1]**(252/m.sum())-1),2),sharpe=round(x.mean()/x.std(ddof=1)*252**.5,2),dd=round(100*(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min(),1))
print('SPY',s(TR))
for K in [(1,.10,0,'gex>1/3','bills'),(1,.16,0,'gex>1/3','bills'),(1,.10,0,'always','bills'),(1,.16,0,'always','bills')]:
    R,inn,t=RR[K];h=[a for a in t if Y[a[0]]>=2020];b=np.array([a[3] for a in h]);k=np.array([a[2] for a in h]);g=np.array([a[4] for a in h])
    print('\n',K,s(R),'median bid $',round(np.median(b),2),'mean premium % strike',round(100*(b/k).mean(),3),'sum pnl % strike',round(100*g.sum(),1),'worst 3',(100*np.sort(g)[:3]).round(2),'on',[str(D[h[i][1]].date()) for i in np.argsort(g)[:3]])
    for c in(.01,.02,.05):
        X=R.copy()
        for i,j,kk,bb,_ in t:X[i]-=c/kk
        print('   fill',c,'worse',s(X))
    print('   2020-22',s(R,m&(Y<=2022)),'2023-25',s(R,Y>=2023))

    yr=(R[m]-rf[m]).sum()/(m.sum()/252);print(' excess per yr %',round(100*yr,2))
    for w in(.5,.7):print('   blend SPY',w,s(w*TR+(1-w)*R),'vs SPY+bills',s(w*TR+(1-w)*rf),'| 2012-19',s(w*TR+(1-w)*R,(Y<=2019)&(np.arange(N)>0)),'SPY+bills',s(w*TR+(1-w)*rf,(Y<=2019)&(np.arange(N)>0)))
# distance of strikes below spot, from the price file
import duckdb
u=duckdb.sql("select date::date d,close from '/tmp/puts/opt/spy/underlying_prices.parquet'").df();u['d']=pd.to_datetime(u.d);c=u.drop_duplicates('d').set_index('d').close.reindex(D).values
for K in [(1,.10,0,'gex>1/3','bills'),(1,.16,0,'always','bills')]:
    h=[a for a in RR[K][2] if Y[a[0]]>=2020];o=np.array([1-a[2]/c[a[0]] for a in h]);print(K,'median strike % below spot',round(100*np.median(o),2),'loss if SPY falls 5/8/12% next day (% of account)',[round(100*np.median((o*0+1-(1-d)/(1-o))),1) for d in(.05,.08,.12)])
q=TR[1:];print('SPY days <= -5% since 2012',[(str(D[1:][i].date()),round(100*q[i],1)) for i in np.where(q<=-.05)[0]])
