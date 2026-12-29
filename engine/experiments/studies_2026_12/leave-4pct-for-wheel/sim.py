import pandas as pd,numpy as np,glob
Q=pd.read_pickle('QQQ.pkl');cal=Q.index;qc=Q.c.values;pos={d:i for i,d in enumerate(cal)}
V={n:pd.read_pickle(n+'.pkl').c.reindex(cal).ffill() for n in('VXN','VIX')}
rk=V['VXN'].rolling(252).rank(pct=True)*100
P=pd.concat(pd.read_parquet(f) for f in sorted(glob.glob('p_*.parquet')));P['d']=pd.to_datetime(P.d);P['x']=pd.to_datetime(P.x)
P=P[(P.ask>=P.bid)];P['mid']=(P.bid+P.ask)/2
q=P.set_index(['d','x','k']).mid;q=q[~q.index.duplicated()].to_dict()
C=P[(P.bid>.03)&((P.x-P.d).dt.days.between(4,11))&(P.dl.between(.1,.3))&((P.ask-P.bid)<=.1*P.mid+.05)].copy()
C['g']=((C.x-C.d).dt.days-7).abs();C=C[C.g==C.groupby('d').g.transform('min')];C['e']=(C.dl-.2).abs()
C=C.sort_values('e').drop_duplicates('d').set_index('d')
# fresh wheel: sell 7d .20d put at bid, hold to expiry, next one the session after; if assigned keep the shares to the end. log-free, compounding on strike cash
def wheel(i,j):
    v=1.;t=i
    while t<j:
        d=cal[t]
        if d not in C.index: t+=1;continue
        c=C.loc[d];e=cal.searchsorted(c.x,side='right')-1
        if e<=t: t+=1;continue
        u=min(e,j)
        if u==e: val=max(c.k-qc[e],0)
        else: val=q.get((cal[u],c.x,c.k),max(c.k-qc[u],0))
        v*=1+(c.bid-.0065-val)/c.k
        if u==e and qc[e]<c.k: return v*(qc[j]/qc[e])*(1-.0001)
        t=e+1 if e+1<=j else j
    return v
W=pd.read_csv('m6/backend/_wheel_equity.csv',index_col=0,parse_dates=True).wheel.reindex(cal).ffill()
T=pd.read_csv('m6/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out'])
rows=[];bad=0
for z in T.itertuples():
    try: s=pd.read_pickle(f'st/{z.t}.pkl')
    except FileNotFoundError: bad+=1;continue
    if z.d_in not in s.index or z.d_out not in s.index or z.d_in not in pos: bad+=1;continue
    a=s.a.reindex(cal).ffill();o=s.o[z.d_in]*s.a[z.d_in]/s.c[z.d_in];i,j=pos[z.d_in],pos[z.d_out]
    if abs(a.iloc[j]/o-1-z.r)>.12 and z.r<.199: bad+=1;continue   # price source disagrees with the log
    for t in range(i,j):
        cur=a.iloc[t]/o-1
        rows.append(dict(e=z.entry,t=z.t,din=z.d_in,d=cal[t],k=t-i,left=j-t,cur=cur*100,r=z.r*100,stk=((1+z.r)/(1+cur)-1)*100,
          vxn=V['VXN'].iloc[t],vix=V['VIX'].iloc[t],rk=rk.iloc[t],dv=(V['VXN'].iloc[t]/V['VXN'].iloc[i-1]-1)*100,
          wh=(wheel(t,j)-1)*100 if cal[j]<=pd.Timestamp('2025-12-12') else np.nan,
          wb=(W.iloc[j]/W.iloc[t]-1)*100 if cal[t]>=W.first_valid_index() and cal[j]<=pd.Timestamp('2026-12-18') and cal[t]>=pd.Timestamp('2020-03-02') else np.nan))
R=pd.DataFrame(rows);R.to_pickle('R.pkl');print('skipped trades',bad,'rows',len(R),'trades',R.groupby('e').apply(lambda g:g.groupby(['t','din']).ngroups).to_dict())
