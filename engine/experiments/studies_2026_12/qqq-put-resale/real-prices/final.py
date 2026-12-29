import sys; sys.argv=['x','/home/user/data/opt/qqq','../data/ndx.csv','../data/vxn.csv','../data/tb.csv','out']; sys.path.insert(0,'/home/user/work')
import iterate as t, pickle, numpy as np, pandas as pd, pyarrow.parquet as pq
G=pickle.load(open('out/chains.pkl','rb')); t.G=G; N=len(G['ix']); cut=G['ix'].searchsorted(pd.Timestamp('2019-01-01'))
P={'11-18':(0,cut),'19-25':(cut,N),'all':(0,N)}; rd=lambda s:{k:round(float(x),2) for k,x in s.items()}
for w in (1,.8,.6,.5,.4,.2):
    o={}
    for k,(a,b) in P.items():
        h=t.bh(G,a,b); r=np.diff(h)/h[:-1]; o[k]=rd(t.stats(np.r_[1,np.cumprod(1+w*r+(1-w)*G['r'][a+1:b])],G,a,b))
    print('QQQ share',w,o)
for v in ((.3,30,'hold',0),(.3,30,'old',0),(.3,30,'now',0),(.3,30,'now@dd20',0),(.5,7,'hold',1),(.15,7,'reset',0)):
    a=[t.stats(t.run(G,v,cut+o,N)[0],G,cut+o,N) for o in range(0,250,12)]; e=t.run(G,v,0,N)[0]; h=t.bh(G,0,N); x,y=np.diff(e)/e[:-1],np.diff(h)/h[:-1]
    print(v,'all',rd(t.stats(e,G,0,N)),'beta',round(np.cov(x,y)[0,1]/y.var(),2),'late starts sharpe',np.percentile([z['sharpe'] for z in a],[0,50,100]).round(2))
L=[]; t.run(G,(.3,30,'now',0),0,N,L)
k=next(i for i,x in enumerate(L) if x[1]=='expire' and x[2]=='p' and x[4]<x[3]); T=L[k-1:k+3]; [print(*x) for x in T]
for x in T:
    if x[1]!='sell': continue
    d=pd.concat([b for b in [pq.read_table(f"/home/user/data/opt/qqq/options_{x[0].year}.parquet",columns=['date','expiration','strike','type','bid','ask','delta']).to_pandas()]])
    m=(pd.to_datetime(d.date)==x[0])&(pd.to_datetime(d.expiration)==x[6])&(d.strike.astype(float)==x[3])&(d.type.str[0].str.lower()==x[2]); print(d[m].to_string(header=False))
