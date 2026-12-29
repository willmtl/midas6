# combined model: each year, fit only on trades already closed before 1 January; score open trade-days of that year
import pandas as pd,numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor as G
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from audit import eps
F='k cur pk pkc since r1 r5 v3 vr udv rng5 clv dstr rsi2 rsi14 bb atr sec5 q5 secE'.split()
P=pd.read_pickle('E_pullback10.pkl');N=pd.read_pickle('E_k0.pkl');A=pd.concat([P.assign(e='PB'),N.assign(e='NO')]);A[F]=A[F].astype(float)
end=A.d+pd.to_timedelta(40,'D');out=[]
for y in range(2020,2027):
    tr=A[(A.din+pd.Timedelta(days=35))<f'{y}-01-01'];te=A[A.din.dt.year==y]
    if len(te)==0 or len(tr)<200: continue
    w=1/tr.groupby(['e','id']).id.transform('size');med=tr[F].median()
    m1=make_pipeline(StandardScaler(),RidgeCV(np.logspace(1,5,9)));m1.fit(tr[F].fillna(med).clip(-1e4,1e4),tr.rem,ridgecv__sample_weight=w)
    m2=G(max_depth=3,max_iter=80,learning_rate=.05,min_samples_leaf=100,random_state=0).fit(tr[F],tr.rem,sample_weight=w)
    out.append(te.assign(ridge=m1.predict(te[F].fillna(med).clip(-1e4,1e4)),trees=m2.predict(te[F])))
O=pd.concat(out)
for m in('ridge','trees'):
    for e in('PB','NO'):
        for nm,a,b in(('2020-22',2020,2022),('2023-26',2023,2026)):
            D=O[(O.e==e)&O.din.dt.year.between(a,b)];auc=roc_auc_score(D.rem<0,-D[m]);day=np.mean([roc_auc_score(g.rem<0,-g[m]) for _,g in D.groupby('k') if (g.rem<0).nunique()==2])
            r=[]
            for q in(0,1): 
                f=D[D[m]<q].sort_values('k').drop_duplicates('id');w=f.dropna(subset=['wf']);r.append(f'sell when forecast < {q}%: {len(f)} of {D.id.nunique()} trades, rest of trade {f.rem.mean():+.1f}%, wheel-keep {(w.wf-w.kf).mean():+.1f}')
            z=D.groupby(pd.qcut(D[m],3,labels=['worst third','mid','best third']),observed=True).rem.mean().round(1).to_dict()
            print(m,e,nm,'AUC(rest is a loss) %.2f, same-day AUC %.2f'%(auc,day),'|',' ; '.join(r),'|',z)
