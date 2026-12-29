"""4% rule (backend/swing_scanner.py BUY rules, live pullback10 entry, +20% limit / 21 sessions) on S&P 500 members of the day,
split by how the stock moved against its usual QQQ beta. Costs 10 bps a side."""
import sys,types;sys.modules.setdefault('yfinance',types.ModuleType('yfinance'));sys.path.insert(0,'/home/user/work/main/backend')
import numpy as np,pandas as pd,os
from swing_scanner import scan
P=pd.read_pickle('px.pkl');I=pd.read_pickle('iv.pkl');Q=P['QQQ'][:'2026-12-28'];cal=Q.index;N=len(cal);q=Q.c.values;COST=.001
rf=(P['^IRX'].c.reindex(cal).ffill().bfill()/100/252).values
mem=pd.DataFrame(False,cal,[t for t in P if t not in('QQQ','SPY','^IRX')])
for t,a,b in zip(I.ticker,I.start_date,I.end_date):
    t=str(t).replace('.','-')
    if t in mem:mem.loc[a:b,t]=True
dv={t:(P[t].raw*P[t].v).groupby(P[t].index.year).mean() for t in mem};DV=pd.DataFrame(dv)
rk=DV.copy()
for y in rk.index:
    ok=[t for t in mem if mem.loc[str(y),t].any()];rk.loc[y,[t for t in mem if t not in ok]]=np.nan
top={y+1:set(rk.loc[y].nlargest(100).index) for y in rk.index}
rq=np.r_[np.nan,q[1:]/q[:-1]-1]
def ret(x,W):return np.r_[np.full(W,np.nan),x[W:]/x[:-W]-1]
q3,q4=ret(q,3),ret(q,4)
X={};T=[]
for t in mem:
    b=P[t].reindex(cal);c0=P[t].c[:'2026-12-28']
    if len(c0)<320:continue
    last=b.c.last_valid_index();o,h,l,c=(b[k].values.copy() for k in'ohlc');f=b.c.ffill().values
    for z in(o,h,l,c):m=np.isnan(z);z[m]=f[m]
    r=pd.Series(np.r_[np.nan,c[1:]/c[:-1]-1]);s=pd.Series(rq);beta=(r.rolling(120,min_periods=100).cov(s)/s.rolling(120,min_periods=100).var()).values;res=(r-beta*s).rolling(120,min_periods=100).std().values
    X[t]=(o,h,l,c,beta,res)
    M=mem[t].values
    for d,_,k,dd,rs,rt in scan(t,c0,len(c0)):
        if not k.startswith('BUY') or d.year<2006:continue
        i=cal.get_loc(pd.Timestamp(d))
        if not M[i] or pd.Timestamp(d)>last:continue
        j=next((j for j in range(i+1,min(i+11,N)) if c[j]<=.97*c[i]),None)
        if j is None or j+1>=N or cal[j+1]>last:continue
        # A: last QQQ drop of 3%+ over 3 or 4 sessions within 20 sessions before the buy decision
        capA=np.nan
        for e in range(j,j-20,-1):
            w=3 if q3[e]<=-.03 else 4 if q4[e]<=-.03 else 0
            if w:capA=(c[e]/c[e-w]-1)/(beta[e-w]*(q[e]/q[e-w]-1));eA=e;break
        # B: pullback itself, signal close -> buy decision, against beta
        qB=q[j]/q[i]-1;rB=c[j]/c[i]-1-beta[i]*qB
        # C: residual over 10 sessions up to the signal's eve; D: 3-session residual z at decision
        rC=c[i-1]/c[i-11]-1-beta[i-11]*(q[i-1]/q[i-11]-1)
        rD=(c[j]/c[j-3]-1-beta[j-3]*(q[j]/q[j-3]-1))/(res[j-3]*3**.5)
        e=o[j+1];x=None
        for z in range(j+1,min(j+22,N)):
            if h[z]>=e*1.2:x=max(e*1.2,o[z]);break
        z=min(z,N-1);done=x is not None or z==j+21
        if x is None:x=c[z]
        T.append(dict(t=t,sig=cal[i],dec=cal[j],i=i,j=j,out=z,rule=k[4:],top=t in top.get(d.year,()),beta=beta[j],capA=capA,qB=qB,rB=rB,rC=rC,rD=rD,rs=rs,done=done,
            r=x/e*(1-COST)**2-1,x=x/e-1-beta[j]*(q[z]/Q.o.values[j+1]-1)))
T=pd.DataFrame(T).dropna(subset=['beta']);T=T[T.beta>.3]
if __name__=='__main__':
    T.to_pickle('T.pkl');pd.to_pickle(X,'X.pkl');np.save('rf.npy',rf)
    T['A']=np.select([T.capA.isna(),T.capA<=.5,T.capA<1.5],['no QQQ drop','held up','usual'],'fell too much')
    T['B']=np.select([(T.qB<=-.01)&(T.rB>-.01),T.rB<=-.05],['pullback was the market','pullback was the stock'],'mixed')
    T['D']=np.select([T.rD>=.5,T.rD<=-1],['3d strong vs QQQ','3d weak vs QQQ'],'normal')
    for U,g0 in(('top100',T[T.top]),('all members',T)):
        g0=g0[g0.done];print('\n##',U,len(g0))
        for per,g in(('06-17',g0[g0.sig<'2018']),('18-26',g0[g0.sig>='2018'])):
            for col in('A','B','D'):
                a=g.groupby(col).agg(n=('r','size'),mean=('r','mean'),med=('r','median'),win=('r',lambda v:(v>0).mean()),bad=('r',lambda v:(v<-.15).mean()),ex=('x','mean'),months=('sig',lambda v:v.dt.to_period('M').nunique()));print(per,'all',len(g),round(g.r.mean()*100,2));print((a*[1,100,100,100,100,100,1]).round(1).to_string())
