"""Usage: python puts_bt.py CHAIN_GLOB UNDERLYING.parquet VIX.csv DTB3.csv DIX.csv OUTDIR"""
import sys,duckdb,numpy as np,pandas as pd,itertools
chain,und,vixf,tbf,dixf,out=sys.argv[1:7];FEE=.0065
u=duckdb.sql(f"select date::date d,close,dividend_amount dv from '{und}' order by 1").df();u['d']=pd.to_datetime(u.d);u=u.drop_duplicates('d').set_index('d')
rv=np.log((u.close+u.dv)/u.close.shift()).rolling(20).std()*252**.5;sma=u.close>u.close.rolling(200).mean()
tr=(u.close+u.dv)/u.close.shift()-1
v=pd.read_csv(vixf);v.columns=[c.lower() for c in v.columns];v=v.assign(d=pd.to_datetime(v.date)).set_index('d').close
g=pd.read_csv(dixf,parse_dates=['date']).set_index('date');gr=(g.gex/g.price**2).rolling(252,min_periods=120).rank(pct=True)
tb=pd.read_csv(tbf,parse_dates=['observation_date']).set_index('observation_date').DTB3.astype(float)
u=u[(u.index>='2012-01-01')&(u.index<='2025-12-12')];D=u.index;N=len(D);S=u.close.values;TR=tr.reindex(D).values
gap=np.r_[0,np.diff(D.values).astype('timedelta64[D]').astype(int)];rf=tb.reindex(D,method='ffill').shift().bfill().values/100*gap/360
pv=lambda s:s.reindex(D,method='ffill').shift().values
sig={'always':np.ones(N,bool),'vix>20':pv(v)>20,'above200d':pv(sma.astype(float))>.5,'gex>1/3':pv(gr)>1/3,'iv>rv':np.ones(N,bool)}
RV=rv.reindex(D).values
q=duckdb.sql(f"""select date::date d,expiration::date x,strike k,bid,ask,abs(delta) dl,implied_volatility iv from '{chain}'
 where type='put' and date>='2012-01-01' and expiration::date-date::date between 1 and 45 and ask>0 and ask>=bid""").df()
q['xd']=pd.to_datetime(q.x).dt.strftime('%Y-%m-%d');q['i']=D.get_indexer(pd.to_datetime(q.d));q['j']=D.searchsorted(pd.to_datetime(q.x),side='right')-1
q=q[(q.i>=0)&(pd.to_datetime(q.x)<=D[-1])];q['n']=q.j-q.i
mk={(i,x,k):(b,a) for i,x,k,b,a in zip(q.i,q.xd,q.k,q.bid,q.ask)}
e=q[(q.bid>0)&(q.n>0)&((q.ask-q.bid)<=np.maximum(.10,.25*(q.ask+q.bid)/2))]
DT={1:(1,1),5:(3,7),21:(15,27)};pick={}
for T,(lo,hi) in DT.items():
    z=e[(e.n>=lo)&(e.n<=hi)]
    for t in(.10,.16,.30,.50):
        y=z[(z.dl-t).abs()<=t*(.2 if t==.5 else .4)].copy();y['a']=(y.n-T).abs();y['b']=(y.dl-t).abs()
        y=y.sort_values(['i','a','n','b']).drop_duplicates('i');pick[T,t]={r.i:(r.j,r.xd,r.k,r.bid,r.ask,r.iv) for r in y.itertuples()}
def run(T,t,ex,f,idle):
    P=pick[T,t];s=sig[f];R=np.zeros(N);inn=np.zeros(N,bool);tr_=[];pos=None;stock=False;miss=0
    for i in range(N):
        # settle / mark the day's return on yesterday's position
        r=rf[i] if i else 0
        if pos:
            j,x,k,m,qty,e0,b0=pos;inn[i]=1;iv_=max(k-S[i],0)
            if i==j: val=iv_+(FEE+.02 if iv_>0 else 0);done=True
            else:
                h=mk.get((i,x,k));miss+=h is None;val=(h[0]+h[1])/2 if h else max(m,iv_);done=False
                if ex and h and h[1]<=.5*b0: val=h[1]+FEE;done=True
            r+=qty*(m-val);
            if done: tr_.append((e0,i,k,b0,(b0-FEE-val)/k));pos=None
            else: pos=(j,x,k,val,qty*1/(1+r),e0,b0)
        elif stock: r=TR[i]
        # decide at close
        if not pos:
            c=P.get(i);go=bool(s[i]) and c is not None and i<N-1
            if go and f=='iv>rv': go=c[5]>RV[i]
            if go:
                j,x,k,b,a,_=c;mid=(b+a)/2;qty=1/k
                r=(1+r)*(1-qty*(mid-b+FEE)-(1e-4 if stock else 0))-1;pos=(j,x,k,mid,qty,i,b);stock=False
            else:
                w=idle=='spy'
                if w!=stock: r=(1+r)*(1-1e-4)-1
                stock=w
        R[i]=r
    return R,inn,tr_,miss
def st(R,m,b=TR):
    x=R[m]-rf[m];y=b[m]-rf[m];eq=np.cumprod(1+R[m]);n=m.sum();be=np.cov(x,y)[0,1]/y.var(ddof=1);al=x-be*y
    c=al-0;h=5;w=al-al.mean();vv=(w@w+2*sum((1-l/(h+1))*(w[l:]@w[:-l]) for l in range(1,h+1)))/n
    return dict(cagr=100*(eq[-1]**(252/n)-1),sharpe=x.mean()/x.std(ddof=1)*252**.5,maxdd=100*(eq/np.maximum.accumulate(np.r_[1,eq])[1:]-1).min(),beta=be,alpha=al.mean()*25200,alpha_t=al.mean()/(vv/n)**.5)
Y=D.year.values;tr_m=(Y<=2019)&(np.arange(N)>0);te_m=Y>=2020
if __name__=='__main__':
    rows=[];RR={}
    for T,t,ex,f,idle in itertools.product(DT,(.10,.16,.30,.50),(0,1),sig,('bills','spy')):
        if(T==1 and ex)or(f=='always' and idle=='spy'):continue
        R,inn,tt,ms=run(T,t,ex,f,idle);K=(T,t,ex,f,idle);RR[K]=(R,inn,tt)
        p=[a for a in tt if Y[a[0]]<=2019];rows.append(dict(dte=T,delta=t,tp50=ex,filter=f,idle=idle,n=len(p),insold=round(100*inn[tr_m].mean()),miss=ms,**st(R,tr_m)))
    r=pd.DataFrame(rows);r.round(3).to_csv(out+'/choose_2012_2019.csv',index=False);pd.set_option('display.width',220)
    print('variants',len(r),'| SPY 2012-19',{k:round(x,2) for k,x in st(TR,tr_m).items()})
    ok=r[r.n>=100];print('beat SPY sharpe',(ok.sharpe>st(TR,tr_m)['sharpe']).sum(),'cagr',(ok.cagr>st(TR,tr_m)['cagr']).sum(),'of',len(ok))
    print(ok.sort_values('sharpe',ascending=False).head(8).round(2).to_string());print(ok.sort_values('cagr',ascending=False).head(8).round(2).to_string())
    print('\nalways-sell, bills:');print(r[(r['filter']=='always')].round(2).to_string())
    pd.to_pickle(dict(RR=RR,r=r,TR=TR,rf=rf,D=D),'/tmp/puts/res.pkl')
