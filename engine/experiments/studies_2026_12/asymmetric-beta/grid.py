import sys
from study import *
W=int(sys.argv[1]);out=[]
D0=build(W,-.02)
MEGA=['AAPL','MSFT','NVDA','AMZN','GOOGL','META','TSLA','AVGO','NFLX','COST','AMD','ADBE','CSCO','ORCL','CRM','QCOM','TXN','INTC']
def wel(a,b):return (a.mean()-b.mean())/np.sqrt(a.var()/len(a)+b.var()/len(b))
for thr in(-.02,-.025,-.03,-.035,-.04):
    D=D0[D0.qr<=thr];D=D.assign(ep=D.d.map(episodes(D.d.unique())));F=first(D)
    l=f'W{W} {thr:+.3f} ep={F.ep.nunique()}'
    for cp in(.25,.5,.67):
        s=(F[F.cap<=cp].groupby('d').x20.mean()-F[F.cap.between(.67 if cp>.5 else .5,1.5)].groupby('d').x20.mean()).dropna();l+=f' | cap{cp} {s.mean()*100:+.2f}% t{t(s):+.1f}'
    r={}
    for k in MEGA:
        m=D[D.k==k];ms=m[m.cap<=.5].drop_duplicates('ep').x20.dropna();mo=m[~m.ep.isin(m[m.cap<=.5].ep)].drop_duplicates('ep').x20.dropna()
        if len(ms)>4 and len(mo)>4:r[k]=((ms.mean()-mo.mean())*100,wel(ms,mo),len(ms))
    x=r.get('MSFT');l+=f' || MSFT diff20 {x[0]:+.2f}% t{x[1]:+.1f} n={x[2]}; megas t>0: {sum(v[1]>0 for v in r.values())}/{len(r)} t>=MSFT: {[k for k,v in r.items() if v[1]>x[1]]}'
    print(l)
# recent
d=D0[D0.d>'2026-12-01'];print(sorted(d.d.dt.date.unique()),d.groupby('d').qr.first().round(3).tolist())
for e,g in d[d.qr<=-.03].groupby('d'):
    g=g[g.k.isin(MEGA)|(g.dv>1e9)];print(e.date(),g[g.cap<=.5].sort_values('dv',ascending=False)[['k','b','sr','cap','f1','f3','f5']].head(15).round(3).to_string(index=False)); print(g[g.k=='MSFT'][['b','sr','cap','f5']].round(3).to_string())
