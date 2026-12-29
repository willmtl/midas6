from port import *
f=lambda z:' | '.join(f"{p} {z[p]['cagr']*100:5.1f}% sh {z[p]['sh']:.2f} dd {z[p]['dd']*100:.0f}%" for p in('TR','TE'))+f" turn {z['turn']:.1f}"
def cap(L):
    ro=lambda a:a.rolling(L,min_periods=int(L*.28)).mean();o=[]
    for m in(rq>0,rq<0):
        r=R.where(m,axis=0);x=rq.where(m);XX=pd.DataFrame({k:x for k in R}).where(r.notna());o.append(ro(r)/ro(XX))
    return o
u,d=cap(250);S=(u-d);sv=S.values
mom=(A/A.shift(250)-1);vol=R.rolling(250,min_periods=200).std();sh=(R.rolling(250,min_periods=200).mean()/vol)
C={}
def go(n_,tg,cost=.001):
    s,to=sim(tg,cost);z=dict(TR=st(s,*TR),TE=st(s,*TE),turn=to/(n/252));C[n_]=s;print(f'{n_:34s}',f(z),flush=True)
go('capture L250 N20',monthly(sv,20,0));go(' cost 30bps',monthly(sv,20,0),.003)
for o in(5,10,15):go(f' rebalance offset {o}',monthly(sv,20,0,o))
for N in(15,30):go(f' N{N}',monthly(sv,N,0))
for L in(200,300):a,b_=cap(L);go(f' L{L}',monthly((a-b_).values,20,0))
go('PLAIN 250d momentum N20',monthly(mom.values,20,0));go('PLAIN 250d momentum N20 off10',monthly(mom.values,20,0,10))
go('250d return/vol N20',monthly(sh.values,20,0));go('high up capture only',monthly(u.values,20,0));go('low down capture only',monthly((-d).values,20,0))
# capture score with momentum removed (cross-sectional rank residual)
M=EL&S.notna()&mom.notna();a=S.where(M).rank(axis=1,pct=True);b=mom.where(M).rank(axis=1,pct=True);a_=a.sub(a.mean(axis=1),axis=0);b_=b.sub(b.mean(axis=1),axis=0)
be=(a_*b_).sum(axis=1)/(b_**2).sum(axis=1);print('avg rank corr with momentum',a.corrwith(b,axis=1).loc['2010':].mean().round(3));go('capture minus momentum',monthly((a_-b_.mul(be,axis=0)).values,20,0))
old=pd.Series({k:A[k].first_valid_index()<pd.Timestamp('2010-01-05') for k in eq});go('only stocks listed by 2010',monthly(S.where(pd.DataFrame(np.tile(old.values,(n,1)),idx,eq)).values,20,0))
E_=EL.values.copy();go('  equal weight, listed by 2010',{i:basket(E_[i]&old.values) for i in range(start,n,21)})
big=DV.rank(axis=1,ascending=False)<=100;go('top 100 by dollar volume',monthly(S.where(big).values,20,0));go('  equal weight of those 100',{i:basket((big&EL).values[i]) for i in range(start,n,21)})
# contribution, drop the best names
tg=monthly(sv,20,0);co=np.zeros(K);w=None
for i in range(start,n-2):
    if i in tg:w=tg[i][:K]
    if w is not None and idx[i]>=pd.Timestamp('2018'):co+=w*Rn[i+2]
top=np.argsort(-co)[:10];print('test top contributors',[(eq[j],round(co[j],2)) for j in top],'total',co.sum().round(2))
x=sv.copy();x[:,top[:5]]=np.nan;go('drop best 5 (hindsight)',monthly(x,20,0))
Y=pd.DataFrame({k:C[k] for k in('capture L250 N20','PLAIN 250d momentum N20')});Y['QQQ']=rq
print(((1+Y).groupby(Y.index.year).prod()-1).loc[2010:].round(2).to_string())
def reg(y,xs,a,b):
    y=(y-rf)[a:b];Z=np.column_stack([np.ones(len(y))]+[(x-rf)[a:b] for x in xs]);c,*_=np.linalg.lstsq(Z,y,rcond=None);e=y-Z@c;se=np.sqrt(np.diag(np.linalg.inv(Z.T@Z))*e.var()*len(y)/(len(y)-Z.shape[1]));return f'alpha/yr {c[0]*252*100:.1f}% t={c[0]/se[0]:.1f} betas {c[1:].round(2)}'
for p in(TR,TE):print(p[0],'vs QQQ',reg(Y.iloc[:,0],[rq],*p),'| vs QQQ+momentum',reg(Y.iloc[:,0],[rq,Y.iloc[:,1]],*p))
j=[eq[k] for k in np.argsort(-np.where(EL.values[-1],sv[-1],-9e9))[:20]];print('today',j)
