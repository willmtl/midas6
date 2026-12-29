import pandas as pd,numpy as np,glob
Q=pd.read_pickle('QQQ.pkl');cal=Q.index;qc=Q.c.values;qa=Q.a.values;pos={d:i for i,d in enumerate(cal)}
g=lambda n:pd.read_pickle(n+'.pkl').c.reindex(cal).ffill()
X=g('VXN');VIX=g('VIX');tb=(g('IRX')/100/252).fillna(0).values;ib=np.r_[0,np.cumsum(tb)]
P=pd.concat(pd.read_parquet(f) for f in sorted(glob.glob('p_*.parquet')));P['d']=pd.to_datetime(P.d);P['x']=pd.to_datetime(P.x)
P=P[P.ask>=P.bid];P['mid']=(P.bid+P.ask)/2
q=P.set_index(['d','x','k']).ask;q=q[~q.index.duplicated()].to_dict()
C=P[(P.bid>.03)&((P.x-P.d).dt.days.between(4,11))&(P.dl.between(.1,.3))&((P.ask-P.bid)<=.1*P.mid+.05)].copy()
C['g']=((C.x-C.d).dt.days-7).abs();C=C[C.g==C.groupby('d').g.transform('min')];C['e']=(C.dl-.2).abs()
C=C.sort_values('e').drop_duplicates('d').set_index('d');CD={d:(r.x,r.k,r.bid) for d,r in zip(C.index,C.itertuples())}
memo={}
def wheel(i,j):
    """fresh wheel from close i to close j: 7d .20d put at the bid, closed at the ASK if still open at j, T-bill interest on cash, dividends on assigned shares"""
    if (i,j) in memo: return memo[i,j]
    v=1.;t=i;res=None
    while t<j:
        c=CD.get(cal[t])
        if c is None: v*=1+tb[t];t+=1;continue
        x,k,bid=c;e=cal.searchsorted(x,side='right')-1
        if e<=t: v*=1+tb[t];t+=1;continue
        u=min(e,j);val=max(k-qc[e],0) if u==e else max(q.get((cal[u],x,k),0)+.0065,k-qc[u],0)
        v*=1+(bid-.0065-val)/k+ib[u]-ib[t]
        if u==e and qc[e]<k: res=v*qa[j]/qa[e]*(1-.0002);break
        if u==e and e<j: v*=1+tb[e];t=e+1
        else: t=u
    memo[i,j]=v if res is None else res;return memo[i,j]
W=pd.read_csv('m6/backend/_wheel_equity.csv',index_col=0,parse_dates=True).wheel.reindex(cal[(cal>='2020-03-02')&(cal<='2026-12-18')])
W=W.reindex(cal)
COST=.10   # % to sell the stock; paid whether it is sold now or at its normal exit
def rows(entry):
    T=pd.read_csv('m6/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out']);out=[]
    for z in T[T.entry==entry].itertuples():
        try: s=pd.read_pickle(f'st/{z.t}.pkl')
        except FileNotFoundError: continue
        if z.d_in not in s.index or z.d_in not in pos or z.d_out not in pos: continue
        c=s.c.reindex(cal).ffill().values;o=s.o[z.d_in];i,j=pos[z.d_in],pos[z.d_out];H=min(i+20,len(cal)-1);H=max(H,j)
        if z.r<.199 and abs(c[j]/o-1-z.r)>.03: continue
        for t in range(i,j):
            cur=c[t]/o-1;rem=(1+z.r)/(1+cur);y=t-1
            f=lambda n:(X.iloc[y]/X.iloc[y-n]-1)*100
            r=dict(id=f'{z.t} {z.d_in.date()}',din=z.d_in,d=cal[t],k=t-i,cur=cur*100,r=z.r*100,vxn=X.iloc[y],c1=f(1),c3=f(3),c5=f(5),c10=f(10),
              ent=(X.iloc[y]/X.iloc[i-1]-1)*100,ma=(X.iloc[y]/X.iloc[y-19:y+1].mean()-1)*100,rng=X.iloc[y]>=X.iloc[max(i-1,0):y+1].max()-1e-9 and t>i+1)
            if cal[H]<=pd.Timestamp('2025-12-12'): r['kf']=(rem*(1-COST/100)*wheel(j,H)-1)*100;r['wf']=((1-COST/100)*wheel(t,H)-1)*100
            if W.iloc[t]>0 and W.iloc[H]>0: r['kl']=(rem*(1-COST/100)*W.iloc[H]/W.iloc[j]-1)*100;r['wl']=((1-COST/100)*W.iloc[H]/W.iloc[t]-1)*100
            out.append(r)
    return pd.DataFrame(out)
if __name__=='__main__':
    for e in('pullback10','k0'):
        R=rows(e);R.to_pickle(f'A_{e}.pkl');print(e,'trades',R.id.nunique(),'fresh',R.dropna(subset=['wf']).id.nunique(),'logged',R.dropna(subset=['wl']).id.nunique())
