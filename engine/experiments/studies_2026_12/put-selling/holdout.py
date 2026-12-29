"""Judge the pre-chosen variants on 2020 to 12 Dec 2025. Run after puts_bt.py (reads its /tmp/puts/res.pkl)."""
import numpy as np,pandas as pd
z=pd.read_pickle('/tmp/puts/res.pkl');RR,r,TR,rf,D=[z[k] for k in('RR','r','TR','rf','D')];Y=D.year.values;m=Y>=2020
def st(R,m):
    x=R[m]-rf[m];y=TR[m]-rf[m];e=np.cumprod(1+R[m]);b=np.cov(x,y)[0,1]/y.var(ddof=1);a=x-b*y;w=a-a.mean();n=len(x)
    vv=(w@w+2*sum((1-l/6)*(w[l:]@w[:-l]) for l in range(1,6)))/n
    return dict(cagr=100*(e[-1]**(252/n)-1),sharpe=x.mean()/x.std(ddof=1)*252**.5,maxdd=100*(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min(),beta=b,alpha=a.mean()*25200,alpha_t=a.mean()/(vv/n)**.5 if vv>1e-20 else np.nan)
rng=np.random.default_rng(0)
def boot(R,B=4000,L=20):
    x=(R-rf)[m];y=(TR-rf)[m];n=len(x);k=int(np.ceil(n/L));s=rng.integers(0,n,(B,k));ix=((s[:,:,None]+np.arange(L))%n).reshape(B,-1)[:,:n]
    f=lambda v:v.mean(1)/v.std(1)*252**.5;d=f(x[ix])-f(y[ix]);return np.percentile(d,[5,95]).round(2),round((d>0).mean(),2)
picks={'best Sharpe':(1,.10,0,'gex>1/3','bills'),'best CAGR':(1,.50,0,'gex>1/3','spy'),'closest to post':(1,.16,0,'always','bills')}
pd.set_option('display.width',200);out=[]
print('SPY',{a:round(float(b),2) for a,b in st(TR,m).items()},'| T-bills cagr',round(100*(np.prod(1+rf[m])**(252/m.sum())-1),2))
for k,K in picks.items():
    R,inn,t=RR[K];p=[a for a in t if Y[a[0]]>=2020];g=np.array([a[4] for a in p])
    print(k,K,'trades',len(p),'win%',round(100*(g>0).mean(),1),'worst% of strike',round(100*g.min(),2),{a:round(float(b),2) for a,b in st(R,m).items()},'sharpe diff 90% CI, P>0',boot(R))
    print('   by year',{int(y):round(100*(np.prod(1+R[Y==y])-1),1) for y in range(2020,2026)})
print('   SPY by year',{int(y):round(100*(np.prod(1+TR[Y==y])-1),1) for y in range(2020,2026)})
h=pd.DataFrame([dict(zip(('dte','delta','tp50','filter','idle'),K),**st(RR[K][0],m)) for K in RR]);h.round(3).to_csv('/data/studies/put-selling/all_2020_2025.csv',index=False)
s=st(TR,m);q=h.merge(r[['dte','delta','tp50','filter','idle','n','sharpe','cagr']],on=['dte','delta','tp50','filter','idle'],suffixes=('','_train'))
print('\nAll 180 on held-back years (descriptive): beat SPY sharpe',(h.sharpe>s['sharpe']).sum(),'cagr',(h.cagr>s['cagr']).sum(),'both',((h.sharpe>s['sharpe'])&(h.cagr>s['cagr'])).sum(),'rank corr train/test sharpe',round(q[['sharpe','sharpe_train']].corr('spearman').iloc[0,1],2))
print(h.sort_values('sharpe',ascending=False).head(6).round(2).to_string());print(h.sort_values('cagr',ascending=False).head(4).round(2).to_string())
print(h[h['filter']=='always'].round(2).to_string())
print('8 that beat SPY sharpe in 2012-19, on 2020-25:');print(q[(q.n>=100)&(q.sharpe_train>1.07)].round(2).to_string())
