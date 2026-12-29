"""Usage: python puts.py REPO_DIR DIX.csv vix.csv OUTDIR [VIX_THREAD_TRADES.csv]"""
import sys,duckdb,numpy as np,pandas as pd
repo,dix,vix,out=sys.argv[1:5]
g=pd.read_csv(dix,parse_dates=['date']).rename(columns={'date':'d'}).sort_values('d')
v=pd.read_csv(vix);v.columns=[c.lower() for c in v.columns];v['d']=pd.to_datetime(v['date'])
sg=g.merge(v[['d','close']].rename(columns={'close':'vix'}),on='d',how='left')
sg['g1']=(sg.gex/sg.price**2).rolling(252,min_periods=120).rank(pct=True).shift();sg['v1']=sg.vix.shift();sg['neg1']=(sg.gex.shift()<0)
sg=sg[['d','g1','v1','neg1']]
def trades(t):
    q=duckdb.sql(f"""with u as (select distinct on (date::date) date::date d,close from '{repo}/{t}/underlying_prices.parquet'),
    dl(delta) as (values (.10),(.16),(.30)), tn(dte,a,b) as (values (7,5,9),(30,25,35),(45,40,50)),
    o as (select date::date d,expiration::date e,strike k,bid,ask,abs(delta) dlt,expiration::date-date::date n from '{repo}/{t}/options_20[12]*.parquet'
      where type='put' and bid>0 and ask>=bid and ask-bid<=greatest(.10,.25*(ask+bid)/2) and date>='2012-05-01' and abs(delta) between .05 and .45),
    c as (select o.*,tn.dte,dl.delta tgt,row_number() over (partition by o.d,tn.dte,dl.delta order by abs(n-tn.dte),abs(dlt-dl.delta)) rn
      from o join tn on n between a and b join dl on abs(dlt-dl.delta)<=.4*dl.delta)
    select c.d,e,k,bid,ask,dlt,n,dte,tgt,ue.close se from c join u ue on ue.d=c.e where rn=1 order by 1""").df()
    q['d']=pd.to_datetime(q.d);q['pnl']=q.bid-.0065-np.maximum(q.k-q.se,0);q['r']=q.pnl/q.k*100;q['tk']=t
    return q.merge(sg,on='d').dropna(subset=['g1','v1'])
rng=np.random.default_rng(0)
def p(r,s,n=3000):
    f=lambda s:r[~s].mean()-r[s].mean();o=f(s);return o,np.mean([f(np.roll(s,k))>=o for k in rng.integers(60,len(s)-60,n)])
a=pd.concat([trades(t) for t in('spy','qqq')]);a['low']=a.g1<1/3;a['hv']=a.v1>25;a.to_csv(out+'/puts_trades.csv',index=False)
cv=lambda r:r[r<=r.quantile(.05)].mean()
rows=[]
for (t,n,dl),x in a.groupby(['tk','dte','tgt']):
    x=x.sort_values('d');o,pv=p(x.r.values,x.low.values);k,s=x[~x.low],x[x.low]
    rows.append(dict(tk=t,dte=n,delta=dl,n=len(x),skip=round(x.low.mean(),2),all=x.r.mean(),kept=k.r.mean(),skipped=s.r.mean(),p=pv,win_k=(k.r>0).mean(),win_s=(s.r>0).mean(),sr_all=x.r.mean()/x.r.std(),sr_kept=k.r.mean()/k.r.std(),cvar_all=cv(x.r),cvar_kept=cv(k.r),worst_k=k.r.min(),worst_s=s.r.min(),
      hv_n=int(x.hv.sum()),hv_skip=(x[x.hv].low).mean(),hvlow=x[x.hv&x.low].r.mean(),hvok=x[x.hv&~x.low].r.mean(),lvlow=x[~x.hv&x.low].r.mean(),lvok=x[~x.hv&~x.low].r.mean()))
print(pd.DataFrame(rows).round(3).to_string())
per=lambda d:np.select([d<'2018',d<'2020',d<'2022',d<'2024'],['12-17','18-19','20-21','22-23'],'24-25')
for t,n,dl in(('spy',7,.16),('spy',30,.30),('qqq',30,.30)):
    x=a[(a.tk==t)&(a.dte==n)&(a.tgt==dl)].copy();x['per']=per(x.d)
    print(f'\n{t} {n}d {dl} mean % by period');print(x.pivot_table(index='per',columns='low',values='r',aggfunc=['mean','count']).round(3).to_string())
    print(x.pivot_table(index='hv',columns='low',values='r',aggfunc=['mean','count','min']).round(3).to_string())
if len(sys.argv)>5:
    w=pd.read_csv(sys.argv[5]);print('\nVIX study cols',list(w.columns))
