"""Usage: python calls.py OPT_REPO DIX.csv PX_DIR"""
import sys,json,duckdb,numpy as np,pandas as pd
R,DIX,PX=sys.argv[1:4]
def yh(t):
    r=json.load(open(f'{PX}/{t}.json'))['chart']['result'][0];q=r['indicators']['quote'][0];i=pd.to_datetime(r['timestamp'],unit='s').normalize()
    f=pd.DataFrame({'o':q['open'],'c':q['close'],'a':r['indicators']['adjclose'][0]['adjclose']},i).dropna();return f[~f.index.duplicated()]
Q,S=yh('QQQ'),yh('SPY');em=lambda s,n:s.ewm(span=n,adjust=False,min_periods=n).mean()
c=Q.a;r=c.pct_change();rm=S.a.pct_change().reindex(c.index);b=(r.rolling(60).cov(rm)/rm.rolling(60).var()).shift(1);rs=r-b*rm
eq=np.log((1+rs).clip(lower=1e-6)).fillna(0).cumsum();dd=np.exp(eq-eq.rolling(60).max())-1
risk=np.sqrt(em(rs.clip(upper=0)**2,14))+(-dd).clip(lower=0)*.1;srt=em((em(rs,14)/risk).where(risk>1e-8,0).where(risk.notna()),3)
sig=((c<em(c,50))&(srt<0)&(Q.c<Q.o)).shift(1).fillna(False).astype(bool).astype(bool)
f=f"'{R}/qqq/options_20*.parquet'"
gq=duckdb.sql(f"select date::date d,sum(gamma*open_interest*(case when type='call' then 1 else -1 end)) g from {f} where expiration::date-date::date between 1 and 60 group by 1 order by 1").df();gq=pd.Series(gq.g.values,pd.to_datetime(gq.d))
sm=pd.read_csv(DIX,parse_dates=['date']).set_index('date');sp=(sm.gex/sm.price**2).rolling(252,min_periods=120).rank(pct=True)
ix=Q.index[(Q.index>='2012-03-01')&(Q.index<='2025-12-12')]
L={'QQQ gamma<0':(gq.reindex(ix)<0).shift(1).fillna(False).astype(bool),'S&P gamma low third':(sp.reindex(ix)<1/3).shift(1).fillna(False).astype(bool)}
ch=duckdb.sql(f"""select date::date d,expiration::date e,strike k,type tp,bid,ask,abs(delta) dl from {f} where expiration::date-date::date between 4 and 10 and bid>0 and ask>=bid
 and ask-bid<=.1*(ask+bid)/2+.05 and abs(delta) between .1 and .6 and date>='2012-03-01'""").df()
for x in('d','e'):ch[x]=pd.to_datetime(ch[x])
ch['w']=(ch.e-ch.d).dt.days.sub(7).abs()
def sel(tp,t):
    x=ch[(ch.tp==tp)&((ch.dl-t).abs()<=.1)].copy();x['z']=(x.dl-t).abs();return x.sort_values(['d','w','z']).drop_duplicates('d').set_index('d')
O={('p',.2):sel('put',.2),('c',.5):sel('call',.5),('c',.3):sel('call',.3),('p',.1):sel('put',.1),('p',.3):sel('put',.3)}
mk=duckdb.sql(f"select date::date d,expiration::date e,strike k,type tp,(bid+ask)/2 m from {f} where expiration::date-date::date between 0 and 10 and date>='2012-03-01'").df()
MK=dict(zip(zip(pd.to_datetime(mk.d),pd.to_datetime(mk.e),mk.k,mk.tp),mk.m))
px=Q.c;div=(Q.a.pct_change()-Q.c.pct_change()).fillna(0)*Q.c.shift()
E_=lambda e:ix[ix.searchsorted(e,'right')-1]
def wheel(cd,bid,pd_=None):
    cash,sh,op,v=1.,0.,None,[];n=0
    for d in ix:
        s=px[d];cash+=sh*div[d] if abs(div[d])>.05 else 0
        if op and d>=op['x']:
            if op['tp']=='put' and s<op['k']:cash-=op['n']*op['k'];sh+=op['n']
            if op['tp']=='call' and s>op['k']:cash+=op['n']*op['k'];sh-=op['n']
            op=None
        if op is None:
            tp='call' if sh>1e-9 else 'put';o=None
            if tp=='put':
                z=.2 if pd_ is None else pd_[d]
                if z>0:o=O['p',z]
            elif sig[d] and cd[d]>0:o=O['c',cd[d]]
            if o is not None and d in o.index:
                q=o.loc[d];p=(q.bid if bid else (q.bid+q.ask)/2)-.0065;m=sh if tp=='call' else cash/q.k
                if E_(q.e)>d:cash+=m*p;op=dict(tp=tp,k=q.k,e=q.e,x=E_(q.e),n=m,m=(q.bid+q.ask)/2);n+=tp=='call'
        if op:op['m']=MK.get((d,op['e'],op['k'],op['tp']),op['m'])
        v.append(cash+sh*s-(op['n']*op['m'] if op else 0))
    return pd.Series(v,ix),n
def st(v):
    r=v.pct_change().dropna();return f"{((v.iloc[-1]/v.iloc[0])**(252/len(r))-1)*100:5.1f}/{r.mean()/r.std()*252**.5:.2f}/{(v/v.cummax()-1).min()*100:5.1f}"
one=pd.Series(.5,ix);V={'base':one}
for n,l in L.items():V|={f'no call: {n}':one.where(~l,0),f'no call unless: {n}':one.where(l,0),f'.30 call: {n}':one.where(~l,.3),f'.30 call unless: {n}':one.where(l,.3)}
print({n:round(l.mean(),2) for n,l in L.items()});print('CAGR/Sharpe/maxDD: 2012-19 | 2020-25 | all | calls sold')
for bid in(0,1):
    print('fills at','bid' if bid else 'mid')
    for n,cd in V.items():w,k=wheel(cd,bid);print(f"  {n:40}{st(w[:'2019'])} | {st(w['2019-12-31':])} | {st(w)} | {k}")
o=O['c',.5].copy();o=o[o.index.isin(ix)&sig.reindex(o.index).fillna(False)];o['s1']=[px[E_(e)] for e in o.e];o['r']=((o.bid+o.ask)/2-np.maximum(o.s1-o.k,0))/px.reindex(o.index)*100
for n,l in L.items():
    z=l.reindex(o.index);print('call P&L % of spot, all signal days,',n,o.groupby(z).r.agg(['mean','std','count']).round(3).to_dict('index'),'| 2020+',o[o.index>='2020'].groupby(z).r.mean().round(3).to_dict())
# Added after seeing one variant pass on 17 of 291 signal days: does skipping 17 random signal days do as well?
sh=lambda v:(lambda r:r.mean()/r.std()*252**.5)(v.pct_change().dropna())
two=lambda w:(sh(w[:'2019']),sh(w['2019-12-31':]))
b0=two(wheel(one,0)[0]);n0='QQQ gamma<0';g1=two(wheel(V['no call unless: '+n0],0)[0]);days=o.index[~L[n0].reindex(o.index)];rng=np.random.default_rng(0);hit=[]
for _ in range(120):
    x=one.copy();x[rng.choice(o.index,len(days),replace=False)]=0;t=two(wheel(x,0)[0]);hit.append((t[0]-b0[0]>=.05 and t[1]-b0[1]>=.05, min(t[0]-b0[0],t[1]-b0[1])>=min(g1[0]-b0[0],g1[1]-b0[1])))
print('gamma gain',[round(a-b,3) for a,b in zip(g1,b0)],'days skipped',len(days),[str(x.date()) for x in days],'random skips that pass',np.mean(hit,axis=0).round(3))
