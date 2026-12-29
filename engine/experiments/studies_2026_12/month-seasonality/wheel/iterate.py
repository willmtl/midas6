"""Daily-marked QQQ wheel on real quotes: sell at bid, buy back at ask, mark at mid. Cash-secured, no margin.
Variants chosen on 2011-2018 by Sharpe, judged on 2019-2025. usage: iterate.py OPT ndx vxn tb OUT"""
import sys, glob, itertools, pickle, os, numpy as np, pandas as pd, pyarrow.parquet as pq
from concurrent.futures import ProcessPoolExecutor
OPT,NDX,VXN,TB,OUT=sys.argv[1:6]; COM=.0065; SH=.01
def ser(p): return pd.to_numeric(pd.read_csv(p,index_col=0,parse_dates=[0]).iloc[:,0],errors='coerce').dropna()
def year(f):
    c=['expiration','strike','type','bid','ask','date','delta']; o=[]
    for b in pq.ParquetFile(f).iter_batches(400000,columns=c):
        d=b.to_pandas(); d['date']=pd.to_datetime(d.date); d['expiration']=pd.to_datetime(d.expiration)
        for k in ('strike','bid','ask','delta'): d[k]=d[k].astype('float32')
        d=d[(d.expiration-d.date).dt.days.between(0,14)&(d.ask>0)&(d.ask>=d.bid)]; d['type']=d.type.str[0].str.lower(); o.append(d)
    d=pd.concat(o).sort_values(['date','expiration','type','strike']); r={}
    for (a,e,t),g in d.groupby(['date','expiration','type'],sort=False): r.setdefault(a,{}).setdefault(e,{})[t]=tuple(g[x].values.astype(float) for x in ('strike','bid','ask','delta'))
    return r
def load():
    ch={}
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(year,sorted(glob.glob(OPT+'/options_*.parquet'))): ch.update(r)
    u=pd.read_parquet(OPT+'/underlying_prices.parquet'); u['date']=pd.to_datetime(u.date); u=u.set_index('date').sort_index()[['close','dividend_amount']].astype(float)
    n=ser(NDX); m=n.rolling(200).mean(); v=ser(VXN)
    f=pd.DataFrame({'below200':n<m,'bear':(n<m)&(m.pct_change(21)<0),'dd20':n/n.rolling(252).max()<.8}).shift(1)
    f['iv80']=(v.rolling(252).rank(pct=True)>=.8).shift(1).reindex(f.index,method='ffill')
    u=u[u.index>=min(ch)]; f=f.reindex(u.index,method='ffill').fillna(False).astype(bool)
    r=ser(TB).reindex(u.index,method='ffill').values/100/252
    return dict(ch=ch,ix=u.index,c=u.close.values,dv=u.dividend_amount.values,f={k:f[k].values for k in f},r=r)
RNG={7:(4,14),30:(20,45),45:(35,60)}
def sel(D,i,ty,dte,K=None,delta=None):
    e=D['ch'].get(D['ix'][i]); S=D['c'][i]
    if not e: return None
    lo,hi=RNG[dte]; x=[(abs((k-D['ix'][i]).days-dte),k) for k in e if lo<=(k-D['ix'][i]).days<=hi and ty in e[k]]
    if not x: return None
    ex=min(x)[1]; k,b,a,dl=e[ex][ty]; ok=(b>COM)&((a-b)<=np.maximum(.25*(a+b)/2,.10))&(b>=np.maximum((k-S) if ty=='p' else (S-k),0)-.01*S)
    if not ok.any(): return None
    t=np.where(ok,abs(k-K) if K is not None else abs(abs(dl)-delta),1e9); j=t.argmin()
    if t[j]>(.02*S if K is not None else .08): return None
    return dict(ty=ty,k=k[j],ex=ex,px=b[j]-COM,tv=(b[j]+a[j])/2-max((k[j]-S) if ty=='p' else (S-k[j]),0))
def run(D,v,i0,i1,log=None):
    pd_,dte,after,tp=v; ix,c,F=D['ix'],D['c'],D['f']; cash=1.;sh=0.;op=None;K0=None;eq=[];n=0
    for i in range(i0,i1):
        S=c[i]; cash*=1+(D['r'][i] if i>i0 else 0); cash+=sh*D['dv'][i] if i>i0 else 0; val=0
        if op:
            itm=max((op['k']-S) if op['ty']=='p' else (S-op['k']),0); q=D['ch'].get(ix[i],{}).get(op['ex'],{}).get(op['ty']); ask=None
            if q is not None:
                j=np.searchsorted(q[0],op['k']-1e-4)
                if j<len(q[0]) and abs(q[0][j]-op['k'])<1e-3 and q[2][j]-q[1][j]<=max(.5*(q[2][j]+q[1][j])/2,.2): ask=q[2][j]; op['tv']=max((q[1][j]+ask)/2-itm,0)
            if i+1>=len(ix) or ix[i+1]>op['ex']:            # last close at or before expiry
                if op['ty']=='p':
                    if S<op['k']: cash-=op['n']*op['k']; sh+=op['n']; K0=op['k']
                elif S>op['k']: cash+=op['n']*op['k']; sh=0.; K0=None
                if log is not None: log.append((ix[i],'expire',op['ty'],op['k'],S,cash+sh*S))
                op=None
            elif tp and ask is not None and ask+COM<=.5*op['px']: cash-=op['n']*(ask+COM); op=None
        if op is None:
            if sh>0:
                sell=(S>=K0 and after!='ride') or after=='reset' or (after in('ride','exit200') and F['below200'][i])
                if sell: cash+=sh*(S-SH); sh=0.; K0=None
            if sh>0:
                a=after; sig={'now@dd20':'dd20','now@bear':'bear','now@iv80':'iv80'}.get(a); o=None
                if a=='now' or (sig and F[sig][i]): o=sel(D,i,'c',dte,K=S)
                elif a=='old': o=sel(D,i,'c',dte,K=max(K0,S)) 
                elif a in('c30','c15'): o=sel(D,i,'c',dte,delta=.30 if a=='c30' else .15)
                elif a=='covers':
                    o=sel(D,i,'c',dte,K=S)
                    if o and o['px']<K0-S: o=None
                if o: o['n']=sh
            else:
                o=None if after in('ride','exit200') and F['below200'][i] else sel(D,i,'p',dte,delta=pd_)
                if o: o['n']=cash/o['k']
            if o:
                op=o; cash+=o['n']*o['px']; n+=1
                if log is not None: log.append((ix[i],'sell',o['ty'],o['k'],S,o['px'],o['ex']))
        if op: val=-op['n']*(op['tv']+max((op['k']-S) if op['ty']=='p' else (S-op['k']),0))
        eq.append(cash+sh*S+val)
    return np.array(eq),n
def stats(eq,D,i0,i1):
    r=np.diff(eq)/eq[:-1]; x=r-D['r'][i0+1:i1]; y=(D['ix'][i1-1]-D['ix'][i0]).days/365.25
    return dict(cagr=((eq[-1]/eq[0])**(1/y)-1)*100,sharpe=x.mean()/x.std()*252**.5,dd=(eq/np.maximum.accumulate(eq)-1).min()*100)
def bh(D,i0,i1): r=(D['c'][i0+1:i1]+D['dv'][i0+1:i1])/D['c'][i0:i1-1]; return np.r_[1.,np.cumprod(r)]
AFT=['hold','now','old','c30','c15','now@dd20','now@bear','now@iv80','covers','reset','exit200','ride']
VAR=list(itertools.product((.15,.30,.50),(7,30,45),AFT,(0,1)))
def job(v): return [stats(run(G,v,a,b)[0],G,a,b) for a,b in P]
if __name__=='__main__':
    pk=OUT+'/chains.pkl'
    if os.path.exists(pk): G=pickle.load(open(pk,'rb'))
    else: G=load(); pickle.dump(G,open(pk,'wb'),4)
    cut=G['ix'].searchsorted(pd.Timestamp('2019-01-01')); N=len(G['ix']); P=[(0,cut),(cut,N),(0,N)]
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as p: R=p.map(job,VAR,chunksize=6)
    T=pd.DataFrame([dict(pdelta=v[0],dte=v[1],after=v[2],tp=v[3],**{f'{k}_{n}':z[k] for n,z in zip(('tr','te','all'),r) for k in z}) for v,r in zip(VAR,R)]).sort_values('sharpe_tr',ascending=False)
    T.round(3).to_csv(OUT+'/variants.csv',index=False); pd.set_option('display.width',250,'display.max_columns',30)
    print('periods',[(str(G['ix'][a].date()),str(G['ix'][b-1].date())) for a,b in P]); print('QQQ',[{k:round(x,2) for k,x in stats(bh(G,a,b),G,a,b).items()} for a,b in P])
    print('variants',len(T),'\nTOP 12 by 2011-18 Sharpe'); print(T.head(12).round(2).to_string(index=False))
    print('top by 2011-18 CAGR'); print(T.sort_values('cagr_tr',ascending=False).head(6).round(2).to_string(index=False))
    q=stats(bh(G,*P[1]),G,*P[1]); print('variants beating QQQ in test: sharpe',(T.sharpe_te>q['sharpe']).sum(),'cagr',(T.cagr_te>q['cagr']).sum(),'rank corr train/test',round(T.sharpe_tr.corr(T.sharpe_te,method='spearman'),2))
    print(T.groupby('after')[['cagr_tr','sharpe_tr','cagr_te','sharpe_te','dd_te','cagr_all','sharpe_all','dd_all']].median().round(2)); print(T[(T.pdelta==.3)&(T.dte==30)&(T.tp==0)].round(2).to_string(index=False))
    b=T.iloc[0]; v=(b.pdelta,int(b.dte),b.after,int(b.tp)); L=[]; run(G,v,0,N,L); print('WINNER',v); [print(*x) for x in L[:8]]
    st=pd.DataFrame([dict(o=o,**stats(run(G,v,cut+o,N)[0],G,cut+o,N),q=stats(bh(G,cut+o,N),G,cut+o,N)['sharpe']) for o in range(0,250,12)]); print('test-period start dates',st.describe().loc[['min','50%','max']].round(2).to_string(),'beats QQQ sharpe',(st.sharpe>st.q).mean())
    e=run(G,v,cut,N)[0]; r=np.diff(e)/e[:-1]-G['r'][cut+1:N]; h=bh(G,cut,N); s=np.diff(h)/h[:-1]-G['r'][cut+1:N]; rng=np.random.default_rng(0); n=len(r); D=[]
    for _ in range(3000):
        z=(rng.integers(0,n,n//21+1)[:,None]+np.arange(21)).ravel()[:n]%n; D.append((r[z].mean()/r[z].std()-s[z].mean()/s[z].std())*252**.5)
    print('Sharpe diff vs QQQ 90% range',np.percentile(D,[5,50,95]).round(2),'beta',round(np.cov(r,s)[0,1]/s.var(),2))
    yr=pd.Series(run(G,v,0,N)[0],G['ix']).groupby(G['ix'].year).last(); qy=pd.Series(bh(G,0,N),G['ix']).groupby(G['ix'].year).last(); print(pd.DataFrame({'win':yr.pct_change()*100,'qqq':qy.pct_change()*100}).round(1).T.to_string())
