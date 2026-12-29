"""4% rule trades 2010+: S&P 500 members on the signal date, ranked by prior-year dollar volume (1-100 = stand-in for the live list, 101-300 = check group).
Entry pullback10 (first close <= 97% of the signal close within 10 sessions, buy next open). Stores the 21-session path and signs known at the time."""
import sys,glob;sys.path.insert(0,'m6/backend')
import pandas as pd,numpy as np
from concurrent.futures import ProcessPoolExecutor
from swing_scanner import scan
cal=pd.read_pickle('QQQ.pkl').index;Q=pd.read_pickle('QQQ.pkl').c;VX=pd.read_pickle('VIX.pkl').c.reindex(cal).ffill();VN=pd.read_pickle('VXN.pkl').c.reindex(cal).ffill()
import os;L=sorted(f[3:-4] for f in glob.glob('ax/*.pkl'));DROP={'GOOG','FOX','NWS'};L=[t for t in L if t not in DROP]
def one(t):
    s=pd.read_pickle(f'ax/{t}.pkl').reindex(cal);s=s.loc[:s.c.last_valid_index()];y=(s.c*s.v).groupby(s.index.year).agg(['mean','count']);y=y[y['count']>150]['mean']
    s=s.dropna(subset=['c']);sig=[]
    for d,_,k,dd,rs,ret in scan(t,s.c,len(s)):
        if '4% day' in k: sig.append((pd.Timestamp(d),dd,rs,ret))
    c,o,h,l,v=(s[k].values for k in 'cohlv');R=pd.Series(c).pct_change();vol=R.rolling(60).std().shift().values;v50=pd.Series(v).rolling(50).mean().shift().values
    q=Q.reindex(s.index).ffill();rq=q.pct_change().values;m50=pd.Series(c).rolling(50).mean().values;m200=pd.Series(c).rolling(200).mean().values;hi=pd.Series(c).rolling(252).max().values;out=[]
    for d,dd,rs,ret in sig:
        i=s.index.get_loc(d)
        if i<252: continue
        j=next((j for j in range(i+1,min(i+11,len(c))) if c[j]<=.97*c[i]),None)
        if j is None or j+21>=len(c): continue
        e=o[j+1];w=slice(j+1,j+22);P=np.c_[o[w],h[w],l[w],c[w]]/e
        pkk=i-251+int(np.argmax(c[i-251:i+1]));a=max(pkk-252,1);x,z=R.values[a:pkk+1],rq[a:pkk+1];b=np.cov(x[np.isfinite(x)&np.isfinite(z)],z[np.isfinite(x)&np.isfinite(z)])[0,1]/np.nanvar(z) if len(x)>40 else 1.
        out.append(dict(t=t,sig=d,din=s.index[j+1],path=P,vol=vol[i]*100,volj=R.iloc[j-19:j+1].std()*100,sigday=ret*100,sigz=ret/vol[i],vr=v[i]/v50[i],mom12=(c[i-21]/c[i-252]-1)*100,dd=dd*100,own=(dd-b*(q.iloc[i]/q.iloc[pkk]-1))*100,beta=b,
          to50=(m50[j]/c[j]-1)*100,to200=(m200[j]/c[j]-1)*100,pull=(c[j]/c[i]-1)*100,wait=j-i,gapj=R.iloc[j]*100,since_hi=i-pkk,qdd=(q.iloc[j]/q.iloc[max(j-251,0):j+1].max()-1)*100,q200=(q.iloc[j]/q.iloc[j-199:j+1].mean()-1)*100,q20=(q.iloc[j]/q.iloc[j-20]-1)*100,vix=VX[s.index[j]],vxn=VN[s.index[j]]))
    return t,y,out
if __name__=='__main__':
    with ProcessPoolExecutor(os.cpu_count()) as ex: Z=list(ex.map(one,L,chunksize=10))
    H=pd.read_csv('sp/r/S&P 500 Historical Components.csv',parse_dates=['date']).set_index('date').tickers.str.replace('.','-').str.split(',').map(set).sort_index()
    dv=pd.DataFrame({t:y for t,y,_ in Z});T=pd.DataFrame([r for *_,o in Z for r in o]);rk={}
    for y in range(2010,2027):
        m=H[H.index<=f'{y}-01-05'].iloc[-1];r=dv.loc[y-1,[t for t in dv if t in m]].rank(ascending=False);rk[y]=r
    T['rank']=[rk[d.year].get(t,np.nan) for t,d in zip(T.t,T.sig)];T=T[T['rank']<=300].sort_values('din').reset_index(drop=True)
    n5=T.sig.values;T['crowd']=[((n5<=d)&(n5>d-np.timedelta64(10,'D'))).sum() for d in T.sig.values]
    T['mfe']=[(p[:,1].max()-1)*100 for p in T.path];T['g']=np.where(T['rank']<=100,'top','next');T.to_pickle('M.pkl')
    print(T.groupby(['g',T.din.dt.year]).size().unstack(0).T.to_string())
    for g,D in T.groupby('g'): print(g,len(D),(pd.cut(D.mfe,[-1,5,10,15,20,999],right=False).value_counts(normalize=True,sort=False)*100).round(0).to_dict(),'median days to peak',np.median([p[:,1].argmax()+1 for p in D.path]))
    own=pd.read_csv('m6/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in']);own=own[own.entry=='pullback10'];A=set(zip(T.t,T.din));print('repo trades found here',sum((a,b) in A for a,b in zip(own.t,own.d_in)),'of',len(own))
    f=pd.read_csv('/data/studies/luk-pullback/four-percent-rule/fourpct_trades.csv',parse_dates=['sig']);B=set(zip(T.t,T.sig));print('other study trades found here',sum((a,b) in B for a,b in zip(f.t,f.sig)),'of',len(f))
