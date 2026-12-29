import sys; sys.path.insert(0,'/home/user/work')
import live as L, iterate as t, numpy as np, pandas as pd
G,IX,N=L.G,L.IX,L.N; P={'2011-19':(L.at('2011-04-01'),L.at('2020-01-01')),'2020-25':(L.at('2020-03-02'),N)}
def yr(e,a,b): s=pd.Series(e,IX[a:b]).groupby(IX[a:b].year).last(); return (s/s.shift().fillna(1)-1).mul(100).round(1).to_dict()
for k,(a,b) in P.items():
    e=L.run('live',0,a,b)[0]; h=t.bh(G,a,b); x=np.diff(e)/e[:-1]-L.R[a+1:b]; y=np.diff(h)/h[:-1]-L.R[a+1:b]; be=np.cov(x,y)[0,1]/y.var(); al=x-be*y
    print(k,'live noskip',yr(e,a,b)); print(' live skip',yr(L.run('live',1,a,b)[0],a,b)); print(' QQQ',yr(h,a,b)); print(' beta',round(be,2),'alpha %/yr',round(al.mean()*252*100,1),'t',round(al.mean()/al.std()*len(al)**.5,2))
    z=[L.pick(i,'p',.2) is not None for i in range(a,b)]; w=[L.pick(i,'c',.5) is not None for i in range(a,b)]; print(' days a put / call was available',round(np.mean(z),3),round(np.mean(w),3), 'by year',pd.Series(z).groupby(IX[a:b].year).mean().round(2).to_dict())
p0,q0=L.pick,L.quote
def mid(i,ty,d,floor=None):
    f=p0(i,ty,d,floor)
    if f: x=q0(i,f); f['px']=sum(x)/2
    return f
L.pick=mid; L.quote=lambda i,o:(lambda x:None if x is None else (sum(x)/2,)*2)(q0(i,o)); c0=t.COM; t.COM=0
for k,(a,b) in P.items():
    for m in('live','never'): print(k,m,'mid fills, no fees',{z:round(float(v),2) for z,v in t.stats(L.run(m,0,a,b)[0],G,a,b).items()})
L.pick,L.quote,t.COM=p0,q0,c0
for lo,hi in(('2011-04-01','2015-01-01'),('2015-01-01','2020-01-01'),('2020-03-02','2023-01-01'),('2023-01-01','2025-12-15')):
    a,b=L.at(lo),L.at(hi); f=lambda e:{z:round(float(v),2) for z,v in t.stats(e,G,a,b).items()}; print(lo[:4],hi[:4],'live',f(L.run('live',0,a,b)[0]),'QQQ',f(t.bh(G,a,b)))
