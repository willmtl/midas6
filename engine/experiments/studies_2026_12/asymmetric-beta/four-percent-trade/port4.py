import sys;from four import *
X=pd.read_pickle('X.pkl');T=pd.read_pickle('T.pkl');SP=P['SPY'].c.reindex(cal).ffill().values
def cap(t,z):
    c,be=X[t][3],X[t][4]
    w=3 if q3[z]<=-.03 else 4 if q4[z]<=-.03 else 0
    return (c[z]/c[z-w]-1)/(be[z-w]*(q[z]/q[z-w]-1)) if w and be[z-w]>.3 else np.nan
def sim(g,K=5,rank=None,exitf=None,size=None,cost=COST):
    """K equal slots of sleeve equity, idle cash in T-bills, buy next open, +20% limit, 21 sessions; exitf(cap)->True sells next open"""
    E={}
    for x in g.itertuples():E.setdefault(x.j+1,[]).append(x)
    cash=1.;pos={};eq=np.ones(N);flag=set();tr=[]
    for i in range(cal.searchsorted(pd.Timestamp('2006-01-01')),N):
        cash*=1+rf[i]
        for t in list(flag):
            if t in pos:sh,e,i0=pos.pop(t);p=X[t][0][i];cash+=sh*p*(1-cost);tr.append((i0,p/e-1))
        flag=set()
        for x in sorted(E.get(i,[]),key=rank or (lambda x:x.rs)):
            if len(pos)>=K or x.t in pos:continue
            sz=min(eq[i-1]/K*(size(x) if size else 1),cash)
            if sz<=0:continue
            p=X[x.t][0][i];cash-=sz;pos[x.t]=(sz*(1-cost)/p,p,i)
        v=0
        for t in list(pos):
            sh,e,i0=pos[t];o,h,l,c=(X[t][k][i] for k in range(4))
            p=max(e*1.2,o) if h>=e*1.2 else c if i-i0>=20 else None
            if p is not None:cash+=sh*p*(1-cost);tr.append((i0,p/e-1));del pos[t]
            else:
                v+=sh*c
                if exitf and exitf(cap(t,i)):flag.add(t)
        eq[i]=cash+v
    return eq,tr
def st(eq,a,b):
    k=np.flatnonzero((cal>=a)&(cal<=b));r=eq[k]/eq[k-1]-1;x=r-rf[k];c=np.cumprod(1+r);return 100*(c[-1]**(252/len(r))-1),x.mean()/x.std()*252**.5,100*(c/np.maximum.accumulate(np.r_[1,c])[1:]-1).min()
PER=(('2006-06-01','2017-12-31'),('2018-01-01','2026-12-28'))
f=lambda eq:' | '.join('%5.1f%% sh %5.2f dd %4.0f'%st(eq,*p) for p in PER)
if __name__=='__main__':
    print('SPY',f(SP),' QQQ',f(q))
    for U,g in(('top100',T[T.top]),('members',T)):
        print('\n##',U);hu=g.capA<=.5;ov=g.capA>=1.5;nd=g.capA.isna()
        V={'base':(g,{}),'skip held up':(g[~hu],{}),'only held up':(g[hu],{}),'only fell too much':(g[ov],{}),'skip fell too much':(g[~ov],{}),
         'rank most fallen':(g,dict(rank=lambda x:-(x.capA if x.capA==x.capA else 1))),'rank most held up':(g,dict(rank=lambda x:x.capA if x.capA==x.capA else 1)),
         'half size held up':(g,dict(size=lambda x:.5 if x.capA<=.5 else 1)),'skip 3d strong':(g[~(g.rD>=.5)],{}),'only market pullback':(g[(g.qB<=-.01)&(g.rB>-.01)],{}),'skip market pullback':(g[~((g.qB<=-.01)&(g.rB>-.01))],{}),
         'exit if holds up':(g,dict(exitf=lambda c:c<=.5)),'exit if falls too much':(g,dict(exitf=lambda c:c>=1.5)),'exit any 3% QQQ drop':(g,dict(exitf=lambda c:c==c))}
        base=None
        for n,(h,k) in V.items():
            eq,tr=sim(h,**k);print(f'{n:24s} n{len(tr):5d} ',f(eq))
        rng=np.random.default_rng(0);sh=[]
        for _ in range(40):
            h=g[rng.permutation(len(g))>=hu.sum()];e,_t=sim(h);sh.append([st(e,*p)[1] for p in PER])
        print('random skip of',hu.sum(),'trades: Sharpe 5/50/95 pct',np.percentile(sh,[5,50,95],axis=0).round(2).tolist())
        # month-clustered difference, fell too much / held up minus usual
        d=g[g.done]
        for nm,m in(('held up',d.capA<=.5),('fell too much',d.capA>=1.5)):
            for p0,p1 in(('2006','2018'),('2018','2027')):
                z=d[(d.sig>=p0)&(d.sig<p1)];mo=z.dec.dt.to_period('M');u=(z.capA>.5)&(z.capA<1.5);y=z.r.values;D=m[z.index];s=D|u
                yy=y[s];dd=D[s].astype(float).values;Z=np.c_[np.ones(len(yy)),dd];b=np.linalg.lstsq(Z,yy,rcond=None)[0];e=yy-Z@b;G=pd.DataFrame(Z*e[:,None]).groupby(mo[s].values).sum().values;B=np.linalg.inv(Z.T@Z);se=np.sqrt(np.diag(B@(G.T@G)@B))[1]
                print(f'  {nm} minus usual {p0}-{p1}: {b[1]*100:+.1f}% t={b[1]/se:+.1f}')
        # while holding: return still to come after a QQQ 3% drop, by capture
        rows=[]
        for x in d.itertuples():
            o,h,l,c=X[x.t][:4]
            for z in range(x.j+2,x.out):
                k=cap(x.t,z)
                if k==k:
                    e=o[x.j+1];end=max(1.2*e,o[x.out]) if h[x.out]>=1.2*e else c[x.out]
                    rows.append((x.t,x.dec,cal[z],'held up' if k<=.5 else 'usual' if k<1.5 else 'fell too much',end/o[z+1]-1,q[x.out]/Q.o.values[z+1]-1));break
        H=pd.DataFrame(rows,columns=['t','dec','d','k','rest','qq']);H['p']=np.where(H.d<'2018','06-17','18-26');print((H.groupby(['p','k'])[['rest','qq']].agg(['mean','count'])*[100,1,100,1]).round(1).to_string())
        H.to_csv(f'hold_{U}.csv')
