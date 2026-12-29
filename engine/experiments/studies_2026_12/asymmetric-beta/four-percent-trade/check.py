from port4 import *
import sys
U=sys.argv[1];g=T[T.top] if U=='top100' else T
# sanity: independent check of the account against the trade table
eq,tr=sim(g);d=pd.DataFrame(tr,columns=['i','r']);d['y']=cal[d.i].year
print(U,'taken trades by year mean%/n',{int(y):(round(v.r.mean()*100,1),len(v)) for y,v in d.groupby('y')})
z=g[g.done];print('all trades by year',{int(y):(round(v.r.mean()*100,1),len(v)) for y,v in z.groupby(z.dec.dt.year)})
print('extreme trades',z.nsmallest(4,'r')[['t','dec','r']].values.tolist(),z.nlargest(3,'r')[['t','dec','r']].values.tolist())
for K in(5,10):
    print('K',K,'base',f(sim(g,K)[0]))
    for th in(1.25,1.5,2.):
        m=(g.capA>=th);print('  only fell >=',th,m.sum(),f(sim(g[m],K)[0]))
    m=g.capA>=1.5;rng=np.random.default_rng(1);S=[]
    for _ in range(60):S.append([st(sim(g[rng.permutation(len(g))<m.sum()],K)[0],*p)[1] for p in PER])
    S=np.array(S);a=[st(sim(g[m],K)[0],*p)[1] for p in PER];print('  random same-count keep: Sharpe 5/50/95',np.percentile(S,[5,50,95],axis=0).round(2).tolist(),'actual beats random',[(S[:,k]<a[k]).mean().round(2) for k in(0,1)])
    if K==5:
        h=g.capA<=.5
        for c in(.001,.0025):print('  skip held up, cost',c,f(sim(g[~h],K,cost=c)[0]),'| base',f(sim(g,K,cost=c)[0]))
