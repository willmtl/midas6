# Inputs (relative to cwd): sq/DIX.csv (squeezemetrics.com/monitor/static/DIX.csv), px/spx.json and px/v1d.json (Yahoo chart API, ^GSPC and ^VIX1D, 1d), vix/vix.csv (github datasets/finance-vix)
import sys,json,pandas as pd,numpy as np
r=json.load(open('px/spx.json'))['chart']['result'][0];q=r['indicators']['quote'][0]
p=pd.DataFrame({k:q[k] for k in('open','high','low','close')});p['date']=pd.to_datetime(r['timestamp'],unit='s').normalize()
p=p.dropna().drop_duplicates('date',keep='last')
g=pd.read_csv('sq/DIX.csv',parse_dates=['date'])
v=pd.read_csv('vix/vix.csv');v.columns=[c.lower() for c in v.columns];v['date']=pd.to_datetime(v['date'])
d=p.merge(g[['date','price','gex']],on='date').merge(v[['date','close']].rename(columns={'close':'vix'}),on='date').sort_values('date').reset_index(drop=True)
print('n',len(d),d.date.min().date(),d.date.max().date(),'px mismatch>0.2%',((d.price/d.close-1).abs()>.002).sum(),'neg share',round((d.gex<0).mean(),3),'zero open=prevclose',(d.open==d.close.shift()).sum())
lr=np.log(d.close).diff()
d['rv5']=np.sqrt((lr**2).rolling(5).mean());d['rv22']=np.sqrt((lr**2).rolling(22).mean());d['r']=lr
d['rng0']=np.log(d.high/d.low)
d['r5']=d.rng0.rolling(5).mean();d['r22']=d.rng0.rolling(22).mean()
d['n_ret']=lr.shift(-1);d['n_rng']=d.rng0.shift(-1)
O,H,L,C=[d[c].shift(-1) for c in('open','high','low','close')]
d['n_oc']=np.log(C/O);d['n_gap']=np.log(O/d.close)
d['n_mx']=np.maximum(np.log(H/O),np.log(O/L))
d['em']=d.vix/100/np.sqrt(252)
d['neg']=(d.gex<0)*1.
d['gs']=d.gex/d.close**2; d['gr']=d.gs.rolling(252,min_periods=120).rank(pct=True)
d=d.dropna().copy()
per={'all':d,'2011-19':d[d.date<'2020'],'2020-21':d[(d.date>='2020')&(d.date<'2022')],'2022-26':d[d.date>='2022']}
def ols(y,X,lag=10):
    X=np.c_[np.ones(len(X)),X];b,*_=np.linalg.lstsq(X,y,rcond=None);e=y-X@b;u=X*e[:,None];S=u.T@u
    for l in range(1,lag+1):
        G=u[l:].T@u[:-l];S+=(1-l/(lag+1))*(G+G.T)
    I=np.linalg.inv(X.T@X);return b,b/np.sqrt(np.diag(I@S@I)),1-e.var()/y.var()
for k,x in per.items():
    print('\n##',k,len(x),'neg',int(x.neg.sum()))
    for nm,s in(('neg',x[x.neg==1]),('pos',x[x.neg==0])):
        print(nm,'n',len(s),'absret%',round(s.n_ret.abs().mean()*100,2),'range%',round(s.n_rng.mean()*100,2),'VIX',round(s.vix.mean(),1),
          '| breach 1x: close',round((s.n_oc.abs()>s.em).mean()*100,1),'touch',round((s.n_mx>s.em).mean()*100,1),'| 1.5x: close',round((s.n_oc.abs()>1.5*s.em).mean()*100,1),'touch',round((s.n_mx>1.5*s.em).mean()*100,1),'| ret bp',round(s.n_ret.mean()*1e4,1))
    y=np.log(x.n_rng.values);B=np.log(x[['vix','r5','r22','rng0']].values)
    b,t,r0=ols(y,B);b1,t1,r1=ols(y,np.c_[B,x.neg]);b2,t2,r2=ols(y,np.c_[B,x.gr])
    print('log range: base R2 %.3f | +neg b %.3f t %.1f R2 %.3f | +rank b %.3f t %.1f R2 %.3f'%(r0,b1[-1],t1[-1],r1,b2[-1],t2[-1],r2))
    _,_,rg=ols(y,x[['gr']].values);print('gex rank alone R2 %.3f'%rg)
    z=x[(x.date<'2020-02-15')|(x.date>'2020-05-01')]
    for lab,w in(('all',x),('ex-covid',z)):
        b,t,_=ols(w.n_ret.values/w.em.values,np.c_[w.r/w.em,w.neg,w.neg*w.r/w.em]);print(lab,'daily carry pos b %.3f t %.1f; neg extra b %.3f t %.1f'%(b[1],t[1],b[3],t[3]))
        b,t,_=ols(w.n_oc.values/w.em.values,np.c_[w.n_gap/w.em,w.neg,w.neg*w.n_gap/w.em]);print(lab,'gap->intraday pos b %.3f t %.1f; neg extra b %.3f t %.1f'%(b[1],t[1],b[3],t[3]))
print('\nquintiles of trailing-year GEX rank: range, VIX-scaled range, touch1x')
d['q']=pd.cut(d.gr,[0,.2,.4,.6,.8,1],labels=[1,2,3,4,5]);d['sc']=d.n_rng/d.em;d['t1']=d.n_mx>d.em;d['c1']=d.n_oc.abs()>d.em
print(d.groupby('q',observed=True)[['n_rng','vix','sc','t1','c1']].mean().round(4))
print('VIX-matched (within VIX quintile): touch & close 1x breach low vs high GEX half')
d['vq']=pd.qcut(d.vix,5,labels=False);d['hi']=d.gr>d.groupby('vq').gr.transform('median')
print(d.groupby(['vq','hi'])[['vix','n_rng','t1','c1']].mean().round(4))
# OOS walk forward
rows=[]
for y0 in range(2015,2027):
    a=d[d.date<f'{y0}'];b_=d[d.date.dt.year==y0]
    f=lambda x,c:np.c_[np.ones(len(x)),np.log(x[['vix','r5','r22','rng0']]),x[c]] if c else np.c_[np.ones(len(x)),np.log(x[['vix','r5','r22','rng0']])]
    for c in([],['gr'],['neg']):
        w=np.linalg.lstsq(f(a,c),np.log(a.n_rng),rcond=None)[0];rows.append((y0,str(c),((np.log(b_.n_rng)-f(b_,c)@w)**2).sum(),))
o=pd.DataFrame(rows,columns=['y','m','sse']).pivot(index='y',columns='m',values='sse');print(o.round(1));s=o.sum();print('OOS MSE change vs base',(s/s['[]']-1).round(4).to_dict())
print('\n==== leverage-effect controls (past 1/5/22d returns, drawdown)')
d['m5']=np.log(d.close).diff(5);d['m22']=np.log(d.close).diff(22);d['dd']=np.log(d.close/d.close.cummax())
d['dvix']=np.log(d.vix).diff()
d=d.dropna().copy()
base=['vix','r5','r22','rng0'];ext=['r','m5','m22','dd','dvix']
for k,x in {'all':d,'2011-19':d[d.date<'2020'],'2020-21':d[(d.date>='2020')&(d.date<'2022')],'2022-26':d[d.date>='2022']}.items():
    y=np.log(x.n_rng.values);B=np.c_[np.log(x[base].values),x[ext].values]
    _,_,r0=ols(y,B);b,t,r1=ols(y,np.c_[B,x.gr]);print(k,'gr b %.3f t %.1f R2 %.3f->%.3f'%(b[-1],t[-1],r0,r1))
tot=[0,0];win=0
for y0 in range(2015,2027):
    a=d[d.date<f'{y0}'];b_=d[d.date.dt.year==y0];s=[]
    for c in([],['gr']):
        f=lambda x:np.c_[np.ones(len(x)),np.log(x[base]),x[ext],x[c]]
        w=np.linalg.lstsq(f(a),np.log(a.n_rng),rcond=None)[0];s.append(((np.log(b_.n_rng)-f(b_)@w)**2).sum())
    tot[0]+=s[0];tot[1]+=s[1];win+=s[1]<s[0]
print('OOS w/controls',round(tot[1]/tot[0]-1,4),'years better',win,'/12')
print('by period VIX-matched halves: touch/close 1x (low GEX, high GEX)')
for k,x in {'all':d,'2011-19':d[d.date<'2020'],'2020-21':d[(d.date>='2020')&(d.date<'2022')],'2022-26':d[d.date>='2022']}.items():
    x=x.copy();x['vq']=pd.qcut(x.vix,10,labels=False);x['hi']=x.gr>x.groupby('vq').gr.transform('median')
    t=x.groupby('hi')[['vix','t1','c1']].mean().round(3);print(k,t.values.tolist())
r=json.load(open('px/v1d.json'))['chart']['result'][0]
v1=pd.DataFrame({'date':pd.to_datetime(r['timestamp'],unit='s').normalize(),'v1':r['indicators']['quote'][0]['close'],'v1o':r['indicators']['quote'][0]['open']}).dropna()
v1=v1.sort_values('date');v1['v1o_next']=v1.v1o.shift(-1);x=d.merge(v1,on='date').dropna();x=x[(x.v1>0)&(x.v1o_next>0)].copy()
y=np.log(x.n_rng.values);B=np.log(x[['v1o_next','vix','r5','r22','rng0']].values)
print('\nVIX1D era',len(x),x.date.min().date(),'neg',int(x.neg.sum()))
_,_,r0=ols(y,B);b,t,r1=ols(y,np.c_[B,x.gr]);print('gr given next-open VIX1D b %.3f t %.1f R2 %.3f->%.3f'%(b[-1],t[-1],r0,r1))
x['e1']=x.v1o_next/100/np.sqrt(252);x['T']=x.n_mx>x.e1;x['K']=x.n_oc.abs()>x.e1
x['vq']=pd.qcut(x.v1o_next,10,labels=False);x['hi']=x.gr>x.groupby('vq').gr.transform('median')
print(x.groupby('hi')[['v1o_next','T','K']].mean().round(3), len(x))
