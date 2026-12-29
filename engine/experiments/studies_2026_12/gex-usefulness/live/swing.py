"""Usage: python swing.py MAIN_CHECKOUT OPT_REPO DIX.csv PX_DIR"""
import sys,os,json,types,urllib.request,duckdb,numpy as np,pandas as pd
from concurrent.futures import ThreadPoolExecutor
M,R,DIX,PX=sys.argv[1:5];sys.modules['yfinance']=types.ModuleType('yfinance');sys.path.insert(0,M+'/backend')
from swing_scanner import scan,ST
def get(t):
    p=f'{PX}/sw_{t}.json'
    if not os.path.exists(p):
        q=urllib.request.Request(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1262304000&period2=1798500000&interval=1d',headers={'User-Agent':'Mozilla/5.0'});open(p,'wb').write(urllib.request.urlopen(q,timeout=40).read())
    r=json.load(open(p))['chart']['result'][0];q=r['indicators']['quote'][0];f=pd.DataFrame({k:q[k] for k in('open','high','low','close')},pd.to_datetime(r['timestamp'],unit='s').normalize())
    k=np.array(r['indicators']['adjclose'][0]['adjclose'],float)/f.close;f=f.mul(k,axis=0).dropna();return f[~f.index.duplicated()]
def safe(t):
    try:return get(t)
    except Exception as e:return str(e)[:60]
with ThreadPoolExecutor(6) as x:B=dict(zip(ST+['SPY'],x.map(safe,ST+['SPY'])))
print('missing',{t:b for t,b in B.items() if isinstance(b,str)});cal=B['SPY'].index;cal=cal[cal>='2012-05-01']
sm=pd.read_csv(DIX,parse_dates=['date']).set_index('date');sp=(sm.gex/sm.price**2).rolling(252,min_periods=120).rank(pct=True).shift()
g=duckdb.sql(f"select date::date d,sum(gamma*open_interest*(case when type='call' then 1 else -1 end)) g from '{R}/qqq/options_20*.parquet' where expiration::date-date::date between 1 and 60 group by 1 order by 1").df();gq=pd.Series(g.g.values,pd.to_datetime(g.d)).shift()
T=[]
for t in ST:
    b=B[t]
    if isinstance(b,str):continue
    o,h,c=b.open.values,b.high.values,b.close.values
    for d,_,k,*_ in scan(t,b.close,len(b)):
        s=b.index.get_loc(pd.Timestamp(d));j=next((j for j in range(s+1,min(s+11,len(c))) if c[j]<=.97*c[s]),None)
        if j is None or j+21>=len(c) or b.index[j+1]<cal[0]:continue
        e=o[j+1];z=np.flatnonzero(h[j+1:j+22]>=e*1.2);n=j+1+z[0] if z.size else j+21
        path=pd.Series(c[j+1:n+1]/e,b.index[j+1:n+1]);path.iloc[-1]=max(1.2,o[n]/e if n>j+1 else 1.2) if z.size else c[n]/e
        T.append(dict(t=t,dec=b.index[j],a=b.index[j+1],z=b.index[n],r=path.iloc[-1]-1-.002,path=path,k=k,sp=sp.get(b.index[j],np.nan),gq=gq.get(b.index[j],np.nan)))
T=pd.DataFrame(T).sort_values(['a','t']).drop_duplicates(['t','a']).reset_index(drop=True);T.drop(columns='path').to_csv(os.path.dirname(os.path.abspath(__file__))+'/swing_trades.csv',index=False)
def sim(X,cal,N=5):
    E=X.groupby('a').indices;cash=1.;op=[];eq=[];prev=1.
    for d in cal:
        for i in E.get(d,[]):
            q=X.iloc[i]
            if len(op)<N and q.t not in{p[0].t for p in op}:s=min(cash,prev/N);cash-=s;op.append((q,s))
        v=cash+sum(s*q.path.asof(d) for q,s in op);out=[p for p in op if p[0].z<=d]
        for q,s in out:cash+=s*(1+q.r);v-=.002*s
        op=[p for p in op if p[0].z>d];prev=v;eq.append(v)
    return pd.Series(eq,cal)
def st(v):r=v.pct_change().dropna();return ((v.iloc[-1]/v.iloc[0])**(252/len(r))-1)*100,r.mean()/r.std()*252**.5,(v/v.cummax()-1).min()*100
f=lambda q:'%5.1f/%.2f/%5.1f'%q
for nm,l,end in(('S&P gamma low third',T.sp<1/3,'2026-12-24'),('QQQ gamma<0',T.gq<0,'2025-12-12')):
    ok=(T.sp if 'S&P' in nm else T.gq).notna()&(T.dec<=end);X=T[ok].copy();l=l[ok];C=cal[cal<=end];print(f'\n{nm}: trades {len(X)}, low share {l.mean():.2f}; mean % low {X.r[l].mean()*100:.2f} (n {l.sum()}, win {(X.r[l]>0).mean():.2f}), other {X.r[~l].mean()*100:.2f} (n {(~l).sum()}, win {(X.r[~l]>0).mean():.2f})')
    H=lambda v:(st(v[:'2019']),st(v['2019-12-31':]),st(v));b=H(sim(X,C))
    print('  CAGR/Sharpe/maxDD 2012-19 | 2020+ | all');print('  every signal     ',' | '.join(map(f,b)))
    for w,m in(('skip low gamma',~l),('skip high gamma',l)):
        v=H(sim(X[m],C));print(f'  {w:17}',' | '.join(map(f,v)))
        if v[0][1]-b[0][1]>=.05 and v[1][1]-b[1][1]>=.05:
            rg=np.random.default_rng(0);hits=[]
            for _ in range(60):
                y=H(sim(X.iloc[np.sort(rg.choice(len(X),int(m.sum()),replace=False))],C));hits.append(min(y[0][1]-b[0][1],y[1][1]-b[1][1])>=min(v[0][1]-b[0][1],v[1][1]-b[1][1]))
            print('    PASSES; random skips as good:',np.mean(hits))
