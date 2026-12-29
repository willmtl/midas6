import sys,pickle,types;sys.modules['yfinance']=types.ModuleType('yfinance');sys.path.insert(0,'/home/user/m6main/backend')
import numpy as np,pandas as pd;from swing_scanner import scan,ST
P=pickle.load(open('o.pkl','rb'));V=pd.read_csv('/home/user/willmtl/midas6/congress_votes/results/after_20_days.csv',parse_dates=['vote'])
V['known']=V.vote.where(V.timed==1,V.vote.dt.normalize()+pd.Timedelta(hours=23)); VG={k:g for k,g in V.groupby('stock')}
dv=pd.DataFrame({t:d.dv for t,d in P.items()});y=dv.groupby(dv.index.year).mean();n=dv.groupby(dv.index.year).count();y=y.where(n>150);top={k+1:set(y.loc[k].drop(['SPY','QQQ'],errors='ignore').nlargest(100).index) for k in y.index}
idx=P['SPY'].index;spy=P['SPY'];qq=P['QQQ'];out=[]
for t,b in P.items():
    if t in('SPY','QQQ'):continue
    o,h,c=b.o.values,b.h.values,b.c.values;N=len(c)-1
    for d,_,k,*_ in scan(t,b.c,len(b)-260):
        if k.startswith('WATCH') or pd.Timestamp(d).year<2013:continue
        s=b.index.get_loc(pd.Timestamp(d));j=next((j for j in range(s+1,min(s+11,N+1)) if c[j]<=.97*c[s]),None)
        for mode,q in(('pullback (live)',j),('next open',s)):
            if q is None or q+22>N:continue
            e=q+1;x=np.flatnonzero(h[e:e+21]>=o[e]*1.2);m=e+(x[0] if x.size else 20);r=(max(1.2,o[m]/o[e]) if x.size and x[0]>0 else 1.2 if x.size else c[m]/o[e])-1-.002
            sp=spy.c.asof(b.index[m])/spy.o.asof(b.index[e])-1;D=b.index[e]+pd.Timedelta(hours=9.5)
            g=VG.get(t);z={}
            for w in(5,10,20):
                lo=b.index[e-w]
                u=g[(g.known<D)&(g.known>=lo)] if g is not None else []
                z[f'v{w}']=0 if not len(u) else 2 if u.implied.sum()==0 else int(np.sign(u.implied.sum()));z[f'l{w}']='; '.join(u.law.unique()) if len(u) else ''
            hd=g[(g.known>=D)&(g.known<=b.index[m]+pd.Timedelta(hours=16))] if g is not None else []
            out.append(dict(t=t,mode=mode,rule=k,e=b.index[e],r=100*r,x=100*(r-sp),top=t in top[b.index[e].year],mapped=g is not None,hold=0 if not len(hd) else 2 if hd.implied.sum()==0 else int(np.sign(hd.implied.sum())),**z))
D=pd.DataFrame(out);D.to_csv('trades.csv',index=False);D['ym']=D.e.dt.to_period('M').astype(str);rng=np.random.default_rng(5)
def ci(a,b):
    M=D.ym.unique();mi={m:i for i,m in enumerate(M)}
    f=lambda S:(np.bincount(S.ym.map(mi),S.x,len(M)),np.bincount(S.ym.map(mi),minlength=len(M)));A,B=f(a),f(b);w=rng.multinomial(len(M),[1/len(M)]*len(M),4000)
    with np.errstate(all='ignore'): q=w@A[0]/(w@A[1])-w@B[0]/(w@B[1])
    return np.nanpercentile(q,[2.5,97.5]).round(1)
N={1:'helpful vote',-1:'harmful vote',2:'mixed/neutral',0:'no vote'}
for mode in D['mode'].unique():
  for un,U in(('top 100',D[(D['mode']==mode)&D.top]),('all names',D[(D['mode']==mode)&D.mapped])):
    print(f'\n## {mode} | {un}: n {len(U)} mean {U.r.mean():.1f}% win {100*(U.r>0).mean():.0f}% vs SPY {U.x.mean():.1f}')
    for col in('v5','v10','v20','hold'):
      b=U[U[col]==0]
      for s in(1,-1,2,0):
        a=U[U[col]==s]
        if len(a):print(f'{col:5s}{N[s]:15s} n {len(a):4d} months {a.ym.nunique():3d} mean {a.r.mean():5.1f} med {a.r.median():5.1f} win {100*(a.r>0).mean():3.0f}% vsSPY {a.x.mean():5.1f} worst {a.r.min():4.0f}'+(f' | diff vs no-vote {a.x.mean()-b.x.mean():5.1f} CI {ci(a,b)}  13-19 {a[a.e<"2020"].x.mean()-b[b.e<"2020"].x.mean():.1f} (n{(a.e<"2020").sum()}) 20-26 {a[a.e>="2020"].x.mean()-b[b.e>="2020"].x.mean():.1f}' if s else ''))
S=D[(D['mode']=='pullback (live)')&D.top&(D.v10!=0)&(D.v10!=2)].sort_values('e');print(S[['e','t','v10','r','x','l10']].round(1).to_string(index=False)[:7000])
# QQQ after votes on its largest names
Q=V[V.stock.isin('AAPL MSFT NVDA AMZN META GOOGL AVGO TSLA AMD COST NFLX'.split())&(V.implied!=0)].copy();ix=qq.index;c=qq.c.values
a5=pd.Series(np.r_[c[5:]/c[:-5]-1,[np.nan]*5],ix)*100
for s in(1,-1):
    ds=sorted({pd.Timestamp(x) for x in Q[Q.implied==s].day});v=a5.reindex(ds).dropna();base=a5['2013':].dropna();k=(v.index>='2013');print('QQQ 5 sessions after votes',N[s],'days',len(v),'mean',round(v.mean(),2),'down>3%',round(100*(v<-3).mean()),'| all days',round(base.mean(),2),round(100*(base<-3).mean()),'| se',round(v.std()/len(v)**.5*5**.5**1,2))
