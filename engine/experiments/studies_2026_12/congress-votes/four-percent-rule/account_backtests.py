"""Vote rules on the live 4% pullback rule, run as an account (5 slots of 20%, idle cash in BIL, 10 bp a side), then on a simplified weekly QQQ wheel.
Needs o.pkl (fetch_ohlc.py) and trade logic from backend/swing_scanner.py. Placebo: the same rule with the vote tags dealt to random trades (random weeks for the wheel)."""
import sys,pickle,types,json,time,urllib.request;sys.modules['yfinance']=types.ModuleType('yfinance');sys.path.insert(0,'/home/user/m6main/backend')
import numpy as np,pandas as pd;from swing_scanner import scan;from scipy.stats import norm
from multiprocessing import Pool
def yh(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1293840000&period2=1798502400&interval=1d"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))['chart']['result'][0]
    s=pd.Series(r['indicators'].get('adjclose',r['indicators']['quote'])[0].get('adjclose',r['indicators']['quote'][0]['close']),index=pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize()).dropna();return s[~s.index.duplicated(keep='last')]
P=pickle.load(open('o.pkl','rb'));V=pd.read_csv('/home/user/willmtl/midas6/congress_votes/results/after_20_days.csv',parse_dates=['vote'])
V['known']=V.vote.where(V.timed==1,V.vote.dt.normalize()+pd.Timedelta(hours=23));V=V[V.implied!=0];VG={k:g for k,g in V.groupby('stock')}
ix=P['SPY'].index;ix=ix[ix>='2013-01-02'];T=len(ix);cash=yh('BIL').reindex(ix).ffill().pct_change().fillna(0).values;spy=P['SPY'].c.reindex(ix).pct_change().fillna(0).values
dv=pd.DataFrame({t:d.dv for t,d in P.items()});y=dv.groupby(dv.index.year).mean().where(dv.groupby(dv.index.year).count()>150);top={k+1:set(y.loc[k].drop(['SPY','QQQ']).nlargest(100).index) for k in y.index}
op=ix+pd.Timedelta(hours=9.5);A={t:{k:d[k].reindex(ix).values for k in 'ohc'} for t,d in P.items()}
def tag(t,e,w):
    g=VG.get(t)
    if g is None:return 0
    u=g[(g.known<op[e])&(g.known>=ix[max(0,e-w)])];return int(np.sign(u.implied.sum())) if len(u) else 0
def trade(t,e,X=None):
    a=A[t];o=a['o'][e]
    if not np.isfinite(o):return None
    for i in range(e,min(e+21,T)):
        if X is not None and i==X and i>e:return i,a['o'][i],True          # vote exit at the open
        if a['h'][i]>=1.2*o:return i,max(1.2*o,a['o'][i]) if i>e else 1.2*o,False
    m=min(e+20,T-1);return m,a['c'][m],False
S=[]
for t,b in P.items():
    if t in('SPY','QQQ'):continue
    c=b.c.values;N=len(c)
    for d,_,k,*_ in scan(t,b.c,len(b)-260):
        if k.startswith('WATCH') or pd.Timestamp(d)<ix[0]:continue
        s=b.index.get_loc(pd.Timestamp(d));j=next((j for j in range(s+1,min(s+11,N)) if c[j]<=.97*c[s]),None)
        for mode,q in(('pull',j),('now',s)):
            if q is None or q+1>=N or b.index[q+1] not in ix:continue
            e=ix.get_loc(b.index[q+1]);g=VG.get(t);hx=None
            if g is not None:
                u=g[(g.implied<0)&(g.known>=op[e])&(g.known<ix[min(e+20,T-1)])]
                if len(u):hx=int(op.searchsorted(u.known.min(),side='right'))
            S.append(dict(t=t,e=e,s=s,mode=mode,top=t in top[ix[e].year],hx=hx,sig=str(d),**{f'v{w}':tag(t,e,w) for w in(5,10,20)}))
S=pd.DataFrame(S).drop_duplicates(['t','e','mode']).sort_values(['e','t']).reset_index(drop=True)
def account(R,wt=None,exitv=False,slots=5):
    """daily return; R rows sorted by entry, wt = size multiple (0 skips)"""
    wt=np.ones(len(R)) if wt is None else wt;eq=1.;cs=1.;held={};r=np.zeros(T);by={};n=0
    for i,(t,e,h) in enumerate(zip(R.t,R.e,R.hx)):by.setdefault(e,[]).append((-wt[i],t,wt[i],h))
    for d in range(T):
        p0=eq;cs*=1+cash[d]
        for t in [t for t,v in held.items() if v[1]==d and v[3]]:          # exits at the open
            v=held.pop(t);cs+=v[0]*v[2]*.999
        for _,t,w,h in sorted(by.get(d,[])):
            if w<=0 or t in held or len(held)>=slots:continue
            x=trade(t,d,int(h) if exitv and h==h and h is not None else None)
            if x is None or not np.isfinite(x[1]):continue
            amt=min(cs,p0/slots*w)
            if amt<=0:continue
            held[t]=[amt*.999/A[t]['o'][d],x[0],x[1],x[2],A[t]['o'][d]];cs-=amt;n+=1
        for t in [t for t,v in held.items() if v[1]==d and not v[3]]:v=held.pop(t);cs+=v[0]*v[2]*.999
        for t,v in held.items():
            if np.isfinite(A[t]['c'][d]):v[4]=A[t]['c'][d]
        eq=cs+sum(v[0]*v[4] for v in held.values());r[d]=eq/p0-1
    return r,n
H=ix.searchsorted(pd.Timestamp('2020-01-01'))
def st(r,a=0,b=T):
    x=r[a:b];q=np.cumprod(1+x);z=x-cash[a:b];return 100*(q[-1]**(252/len(x))-1),z.mean()/z.std()*252**.5,100*(q/np.maximum.accumulate(q)-1).min()
f=lambda r:'%5.2f%% / %.3f / %4.0f%% | 13-19 %.2f%%/%.2f | 20-26 %.2f%%/%.2f'%(*st(r),*st(r,0,H)[:2],*st(r,H,T)[:2])
RULES={'skip if vote hurts':lambda v:np.where(v<0,0,1.),'half size if vote hurts':lambda v:np.where(v<0,.5,1.),'1.5x if vote helps':lambda v:np.where(v>0,1.5,1.),'1.5x helps, skip hurts':lambda v:np.where(v>0,1.5,np.where(v<0,0,1.)),'skip any vote':lambda v:np.where(v!=0,0,1.),'only vote-helped stocks':lambda v:np.where(v>0,1.,0)}
def plac(a):
    un,rn,w,seed=a;R=U[un];v=R[f'v{w}'].values;return st(account(R,RULES[rn](np.random.default_rng(seed).permutation(v)))[0])[:2]
U={'top 100':S[(S['mode']=='pull')&S.top].reset_index(drop=True),'all matched':S[(S['mode']=='pull')&S.t.isin(VG)].reset_index(drop=True)}
if __name__=='__main__':
    print('SPY',f(spy));res=[];pool=Pool(4)
    for un,R in U.items():
        b,n=account(R);bs=st(b);print(f'\n## {un}: signals {len(R)}, taken {n}\nbaseline                      CAGR/Sharpe/DD',f(b));res.append((un,'baseline','',n,*bs))
        for w in(5,10,20):
            for rn,g in RULES.items():
                v=R[f'v{w}'].values;r,m=account(R,g(v));s=st(r);p=''
                if w==10:
                    q=np.array(pool.map(plac,[(un,rn,w,i) for i in range(100 if un=='top 100' else 60)]));p=f' || random tags: median {np.median(q[:,0]):.2f}%/{np.median(q[:,1]):.3f}, real beats {100*(s[1]>q[:,1]).mean():.0f}%'
                print(f'{w:2d}d {rn:25s} trades {m:4d}',f(r),p);res.append((un,rn,w,m,*s))
        r,m=account(R,exitv=True);print(f'    sell after a hurting vote  trades {m} (exits possible {R.hx.notna().sum()})',f(r));res.append((un,'sell after a hurting vote','',m,*st(r)))
        N=S[(S['mode']=='now')&(S.v10>0)&(S.top if un=='top 100' else S.t.isin(VG))]
        r,m=account(pd.concat([R,N]).sort_values(['e','t']).drop_duplicates(['t','e']).reset_index(drop=True));print(f'    vote helps: buy at once, no pullback wait; extra signals {len(N)} trades {m}',f(r));res.append((un,'vote helps: no pullback wait',10,m,*st(r)))
    pd.DataFrame(res,columns='universe rule window trades cagr sharpe maxdd'.split()).round(3).to_csv('account_backtests.csv',index=False)
    # simplified wheel: 7-day options priced with Black-Scholes at VXN, sold on the first session of each week, 0.20-delta put; if assigned, 0.30-delta calls until called away
    q=P['QQQ'].c.reindex(ix).values;vx=yh('%5EVXN').reindex(ix).ffill().values/100;wk=pd.Series(range(T),ix).groupby(ix.to_period('W')).first().values
    BIG='AAPL MSFT NVDA AMZN META GOOGL AVGO TSLA AMD COST NFLX'.split();Z=V[V.stock.isin(BIG)]
    close=ix+pd.Timedelta(hours=15.5);sc=np.array([0 if not len(u:=Z[(Z.known<close[i])&(Z.known>=ix[max(0,i-5)])]) else np.sign(u.implied.sum()) for i in wk])
    def wheel(skip):
        eq=1.;sh=False;E=[]
        for n,i in enumerate(wk[:-1]):
            j=wk[n+1];s,v=q[i],vx[i]*1.0;t=7/365;sd=v*t**.5;x=q[j]/s;rf=np.prod(1+cash[i+1:j+1])-1
            if not sh:
                if skip[n]:E.append(rf);continue
                k=np.exp(norm.ppf(.2)*sd+sd*sd/2);d1=-np.log(k)/sd+sd/2;pr=(k*norm.cdf(-(d1-sd))-norm.cdf(-d1))*.95;E.append(pr-max(k-x,0)+rf);sh=x<k
            else:
                k=np.exp(-norm.ppf(.3)*sd+sd*sd/2);d1=-np.log(k)/sd+sd/2;pr=(norm.cdf(d1)-k*norm.cdf(d1-sd))*.95;E.append(x-1+pr-max(x-k,0));sh=x<=k
        E=np.array(E);c=np.cumprod(1+E);rr=np.array([np.prod(1+cash[wk[n]+1:wk[n+1]+1])-1 for n in range(len(E))]);z=E-rr;return 100*(c[-1]**(52.18/len(E))-1),z.mean()/z.std()*52**.5,100*(c/np.maximum.accumulate(c)-1).min()
    g=np.random.default_rng(1);print(f'\n## simplified QQQ wheel: weeks {len(wk)}, after hurting vote {(sc<0).sum()}, helping {(sc>0).sum()}');print('baseline',np.round(wheel(sc*0>1),3))
    W=[('baseline',*wheel(sc*0>1))]
    for nm,m in(('no new put if vote hurts',sc<0),('no new put after any vote',sc!=0)):
        r=wheel(m);pl=np.array([wheel(g.permutation(m)) for _ in range(500)]);W.append((nm,*r));print(nm,np.round(r,3),'random weeks median',np.round(np.median(pl,0),3),'real Sharpe beats',round(100*(r[1]>pl[:,1]).mean()),'%')
    pd.DataFrame(W,columns='rule cagr sharpe maxdd'.split()).round(3).to_csv('wheel_backtests.csv',index=False)
