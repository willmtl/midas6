import sys; sys.path.insert(0,'/home/user/work')
import live as L, iterate as t, numpy as np, pandas as pd
G,IX,N=L.G,L.IX,L.N; f=lambda e,a,b:{z:round(float(v),2) for z,v in t.stats(e,G,a,b).items()}
for nm,a,b in (('2011-19',L.at('2011-04-01'),L.at('2020-01-01')),('2020-25',L.at('2020-03-02'),N),('2011-25',L.at('2011-04-01'),N)):
    h=t.bh(G,a,b); rh=np.diff(h)/h[:-1]; print(nm,'QQQ',f(h,a,b))
    for m in('live','floor','never','recover'):
        for sk in (0,1):
            e=L.run(m,sk,a,b)[0]; r=np.diff(e)/e[:-1]; print('  ',m,'skip',sk,f(e,a,b),'| half QQQ',f(np.r_[1,np.cumprod(1+.5*r+.5*rh)],a,b))
    a2=[t.stats(L.run('live',0,a+j,b)[0],G,a+j,b)['cagr']-t.stats(L.run('never',0,a+j,b)[0],G,a+j,b)['cagr'] for j in range(0,250,20)]; print('  live minus never CAGR by start',np.round(a2,1))
    e=L.run('live',0,a,b)[0]; d=np.diff(e)/e[:-1]-rh; n=len(d); g=np.random.default_rng(0); z=[(d[((g.integers(0,n,n//63+1)[:,None]+np.arange(63)).ravel()[:n])%n]).mean()*252*100 for _ in range(3000)]; print('  live minus QQQ %/yr',round(d.mean()*25200,1),'90%',np.percentile(z,[5,95]).round(1))
