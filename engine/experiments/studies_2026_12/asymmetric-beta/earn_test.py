import sys
from earnlib import *
W=int(sys.argv[1]);X,ks=react();w=X.rolling(W).max().astype(bool);f20=X[::-1].rolling(20,min_periods=1).max()[::-1].shift(-1).fillna(0).astype(bool)
print('days/yr reaction per stock',round(X[ks].loc['2015':'2025'].sum().median()/11,2),'MSFT react abs move',R.MSFT[X.MSFT].abs().mean().round(4),'vs',R.MSFT.abs().mean().round(4))
D=build(W,-.02);D=D[D.k.isin(ks)];ix=D.set_index(['d','k']).index
D['ew']=w.stack().reindex(ix).values.astype(bool)
for thr in(-.025,-.03,-.035):
    d=D[D.qr<=thr];d=d.assign(ep=d.d.map(episodes(d.d.unique())))
    F=first(d);S=F.cap<=.5;N=F.cap.between(.5,1.5)&~F.ew
    for n,m in(('all',S),('no earnings',S&~F.ew),('earnings only',S&F.ew)):print(W,thr,n,m.sum(),{k:v for k,v in spread(F,m,N).items() if k in(5,20)})
