"""Usage: python condor.py CHAIN_GLOB UNDERLYING.parquet DIX.csv vix.csv OUTDIR"""
import sys,duckdb,numpy as np,pandas as pd
chain,und,dix,vix,out=sys.argv[1:6]
u=duckdb.sql(f"select date::date d,close from '{und}' order by 1").df();u['d']=pd.to_datetime(u.d);u=u.drop_duplicates('d')
u['nd']=u.d.shift(-1);u['nclose']=u.close.shift(-1)
cal=u[u.d>='2011-12-01'].dropna()
q=duckdb.sql(f"""select c.date::date d,c.strike k,c.type tp,c.bid,c.ask,abs(c.delta) dl,cal.close s,cal.nclose ns
 from '{chain}' c join cal on c.date::date=cal.d::date and c.expiration::date=cal.nd::date where c.ask>0""").df()
q['d']=pd.to_datetime(q.d)
FEE=.0065
def build(target,lo,hi,mid=False):
    rows=[]
    for d,g in q.groupby('d'):
        s,ns=g.s.iloc[0],g.ns.iloc[0];leg={};ok=True
        for tp,sg in(('put',-1),('call',1)):
            x=g[(g.tp==tp)&((g.k-s)*sg>0)]
            sh=x[(x.dl>=lo)&(x.dl<=hi)&(x.bid>0)]
            if sh.empty: ok=False;break
            sh=sh.loc[(sh.dl-target).abs().idxmin()]
            lg=x[(x.k-sh.k)*sg>0]
            if lg.empty: ok=False;break
            lg=lg.loc[(lg.k-(sh.k+sg*.01*s)).abs().idxmin()];leg[tp]=(sh,lg)
        if not ok: continue
        cr=0;pay=0;itm=0;w=0;hs=0
        for tp,sg in(('put',-1),('call',1)):
            sh,lg=leg[tp];m=lambda o:(o.bid+o.ask)/2
            cr+=(m(sh)-m(lg)) if mid else (sh.bid-lg.ask)
            hs+=(sh.ask-sh.bid+lg.ask-lg.bid)/2
            for o,q_ in((sh,-1),(lg,1)):
                iv=max((ns-o.k)*sg,0);pay+=q_*iv;itm+=iv>0
            w=max(w,abs(lg.k-sh.k))
        fee=0 if mid else 4*FEE+itm*(FEE+.02)
        if cr<=0: rows.append((d,s,ns,cr,w,np.nan,np.nan,hs));continue
        pnl=cr+pay-fee;rows.append((d,s,ns,cr,w,pnl,pnl/(w-cr),hs))
    return pd.DataFrame(rows,columns=['d','s','ns','credit','width','pnl','ror','halfspread'])
g=pd.read_csv(dix,parse_dates=['date']).rename(columns={'date':'d'}).sort_values('d')
v=pd.read_csv(vix);v.columns=[c.lower() for c in v.columns];v['d']=pd.to_datetime(v['date'])
sg=g.merge(v[['d','close']].rename(columns={'close':'vix'}),on='d',how='left')
sg['gs']=sg.gex/sg.price**2
rk=lambda s:s.rolling(252,min_periods=120).rank(pct=True)
sg['g0']=rk(sg.gs);sg['v0']=rk(sg.vix)
for c in('g','v'):sg[c+'1']=sg[c+'0'].shift()
sg['neg1']=(sg.gex<0).shift().astype(float);sg['vixl']=sg.vix.shift()
def stat(x):
    r=x.ror;eq=r.cumsum();return dict(n=len(r),win=round((r>0).mean()*100,1),mean_pct=round(r.mean()*100,2),t=round(r.mean()/r.std()*len(r)**.5,2),sharpe_tr=round(r.mean()/r.std()*252**.5,2),usd_per_contract=round(x.pnl.sum()*100),worst_pct=round(r.min()*100),dd_risk_units=round((eq-eq.cummax()).min(),1))
rng=np.random.default_rng(0)
def shift_p(r,skip,n=5000):
    r=r.values;s=skip.values;f=lambda s:r[~s].mean()-r[s].mean();o=f(s)
    sh=rng.integers(20,len(s)-20,n);return o,np.mean([f(np.roll(s,k))>=o for k in sh])
def report(b,name,sig='g1',cut=1/3,vs='v1'):
    x=b.dropna(subset=['ror',sig,vs]);sk=x[sig]<cut;vk=x[vs]>x[vs].quantile(1-sk.mean())
    o,p=shift_p(x.ror,sk);ov,pv=shift_p(x.ror,vk)
    t=pd.DataFrame({'every day':stat(x),'skip low GEX':stat(x[~sk]),'(the skipped)':stat(x[sk]),'skip high VIX':stat(x[~vk])}).T
    print(f'\n### {name}: kept-minus-skipped GEX {o*100:+.2f} pts p={p:.3f} | VIX {ov*100:+.2f} pts p={pv:.3f}');print(t.to_string())
base=build(.16,.08,.25)
print('dates with next-day expiry',q.d.nunique(),'condors',len(base),'no credit',base.ror.isna().sum())
base=base.merge(sg,on='d',how='left');base.to_csv(out+'/trades.csv',index=False)
print('SPY*10/SPX range',(base.s*10/base.price).quantile([0,.01,.5,.99,1]).round(4).tolist())
print('avg credit',base.credit.mean().round(3),'width',base.width.mean().round(2),'avg half-spread cost',base.halfspread.mean().round(3))
report(base,'PRIMARY')
for a,b_ in(('2012','2018'),('2018','2020'),('2020','2022'),('2022','2024'),('2024','2026')):report(base[(base.d>=a)&(base.d<b_)],f'{a} to {int(b_)-1}')
report(base,'same-day signal',sig='g0',vs='v0');report(base,'cutoff 20%',cut=.2);report(base,'cutoff 50%',cut=.5)
base['posflag']=1-base.neg1;report(base,'negative GEX only',sig='posflag',cut=.5)
x=base.dropna(subset=['ror','g1','v1']).copy();x['vq']=pd.qcut(x.vixl,10,labels=False);x['lo']=x.g1<x.groupby('vq').g1.transform('median')
print('\nVIX-matched halves:');print(x.groupby('lo')[['vixl','ror']].agg(['mean','count']).round(4).to_string())
y=x.ror.values;X=np.c_[np.ones(len(x)),x.g1,x.v1];b,*_=np.linalg.lstsq(X,y,rcond=None);e=y-X@b;I=np.linalg.inv(X.T@X);se=np.sqrt(np.diag(I@((X*e[:,None]).T@(X*e[:,None]))@I));print('ror ~ GEXrank + VIXrank: b',b.round(4),'t',(b/se).round(2))
for t_,l,h,n in((.10,.05,.15,'10 delta'),(.25,.18,.35,'25 delta')):report(build(t_,l,h).merge(sg,on='d',how='left'),n)
report(build(.16,.08,.25,mid=True).merge(sg,on='d',how='left'),'mid prices, no fees')
