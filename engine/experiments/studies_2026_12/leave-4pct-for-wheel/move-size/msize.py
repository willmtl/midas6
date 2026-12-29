import pandas as pd,numpy as np,itertools
from sklearn.metrics import roc_auc_score as auc
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor as GB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from audit import eps
rng=np.random.default_rng(5);T=pd.read_pickle('M.pkl');P=np.stack(T.path);O,Hh,L,C=P.transpose(2,0,1);C1=np.c_[np.ones(len(T)),C[:,:-1]]
T['early']=T.din<'2021';T['top']=T.g=='top';T['month']=T.din.dt.to_period('M')
for k in(3,5): T[f'gain{k}']=(C[:,k-1]-1)*100;T[f'high{k}']=(Hh[:,:k].max(1)-1)*100;T[f'low{k}']=(L[:,:k].min(1)-1)*100;T[f'gz{k}']=T[f'gain{k}']/T.volj
SIG='vol volj sigday sigz vr mom12 dd own beta to50 to200 pull wait gapj since_hi qdd q200 q20 vix vxn crowd'.split();LATER='gain3 high3 low3 gz3 gain5 high5 low5 gz5'.split()
NAME=dict(vol="stock's 60d volatility",volj="stock's 20d volatility",sigday='size of the 4% day',sigz='4% day vs own volatility',vr='4% day volume',mom12='12-month strength',dd='depth of drop',own="stock's own part of drop",beta='beta',to50='distance up to 50d avg',to200='distance up to 200d avg',pull='pullback size',wait='days to pullback',gapj='last day drop',since_hi='days since high',qdd='QQQ off its high',q200='QQQ vs 200d',q20='QQQ 20d return',vix='VIX',vxn='VXN',crowd='4% signals in 10 days',gain3='gain after 3 days',high3='best gain in 3 days',low3='worst dip in 3 days',gz3='3d gain vs volatility',gain5='gain after 5 days',high5='best gain in 5 days',low5='worst dip in 5 days',gz5='5d gain vs volatility')
S={'top<=2020':T.top&T.early,'top 2021+':T.top&~T.early,'next<=2020':~T.top&T.early,'next 2021+':~T.top&~T.early}
print('trades',{k:int(v.sum()) for k,v in S.items()},'episodes',{k:len(set(eps([f'{i} {d.date()}' for i,d in zip(T.t[v],T.din[v])]).values())) for k,v in S.items()})
B=[-1,5,10,15,20,999];print('\nhighest gain in 21 sessions, % of trades');print(pd.DataFrame({k:pd.cut(T.mfe[v],B,right=False,labels=['<5','5-10','10-15','15-20','20+']).value_counts(normalize=True,sort=False)*100 for k,v in S.items()}).round(0).to_string())
print('\nAUC: small move (peak <10%) vs big (20%+). 0.5 = no information, >0.5 = higher value means bigger move')
r=[]
for s in SIG+LATER:
    q=dict(sign=NAME[s]);
    for k,v in S.items():
        d=T[v&((T.mfe<10)|(T.mfe>=20))];q[k]=auc(d.mfe>=20,d[s].fillna(d[s].median()))
    # reaching 20% by group median of sign, split at the early top median
    m=T[S['top<=2020']][s].median()
    for k in('top<=2020','top 2021+','next 2021+'): d=T[S[k]];q['20+ hi/lo '+k]=f"{100*(d.mfe[d[s]>=m]>=20).mean():.0f}/{100*(d.mfe[d[s]<m]>=20).mean():.0f}"
    r.append(q)
A=pd.DataFrame(r).round(2);A['edge']=(A['top<=2020']-.5).abs();print(A.sort_values('edge',ascending=False).drop(columns='edge').to_string(index=False))
N=21;COST=.001
def play(tg,k=0,tg0=None):
    """tg: per-trade target (fraction). k>0: hold with target tg0 for the first k sessions, then switch to tg. returns net return and sessions held"""
    n=len(T);tm=np.repeat(np.asarray(tg,float)[:,None],N,1)
    if k: tm[:,:k]=tg0 if tg0 is not None else .2
    hit=Hh>=1+tm;any_=hit.any(1);d=np.where(any_,hit.argmax(1),N-1);i=np.arange(n)
    return np.where(any_,np.maximum(O[i,d],1+tm[i,d]),C[:,-1])-1-COST,d+1
n=len(T);full=lambda x:np.full(n,x)
WHEEL=.0008   # freed cash earns ~0.08% a session until the 21-session end (your log's wheel figure)
def score(x): r,d=x;return (r+(N-d)*WHEEL)*100
base=score(play(full(.2)))
def line(nm,x):
    s=score(x);o=[nm[:62].ljust(62)]
    for v in S.values(): o.append(f'{s[v].mean():5.1f} ({(s-base)[v].mean():+4.1f})')
    return ' | '.join(o)
print('\nMEAN % PER TRADE over 21 sessions, freed cash earning 0.08%/session (difference vs +20%):',list(S))
for x in(.05,.075,.10,.125,.15,.20,.25,.30,.4,9): print(line('fixed no target' if x==9 else f'fixed +{x*100:g}%',play(full(x))))
print('per session held, fixed: ',{f'{x*100:g}%':{k:round(float(play(full(x))[0][v].sum()/play(full(x))[1][v].sum()*100),2) for k,v in S.items()} for x in(.05,.1,.15,.2,.3)})
# variants, all chosen on top<=2020 only
V={}
for m in(.5,.75,1,1.25,1.5,2,2.5):
    for vv in('vol','volj'):
        t=m*T[vv].values/100*np.sqrt(21);V[f'target = {m} x {vv} x sqrt(21)']=play(t);V[f'target = {m} x {vv} x sqrt(21), 5-30%']=play(np.clip(t,.05,.30))
E0=S['top<=2020']
for s in SIG:
    for q in(1/3,1/2,2/3):
        c=T[s][E0].quantile(q)
        for side in('low','high'):
            m=(T[s]<c) if side=='low' else (T[s]>=c)
            for lo in(.05,.10,.15): V[f'{NAME[s]} {side} (cut {c:.3g}): +{lo*100:g}%, else 20%']=play(np.where(m,lo,.2))
            V[f'{NAME[s]} {side} (cut {c:.3g}): +30%, else 20%']=play(np.where(m,.30,.2))
for k in(3,5):
    for s in(f'gain{k}',f'high{k}',f'low{k}',f'gz{k}'):
        for q in(1/3,1/2,2/3):
            c=T[s][E0].quantile(q)
            for side in('low','high'):
                m=(T[s]<c) if side=='low' else (T[s]>=c)
                for lo in(.05,.10,.15,.30): V[f'{NAME[s]} {side} (cut {c:.3g}): then +{lo*100:g}%, else 20%']=play(np.where(m,lo,.2),k)
Z=pd.DataFrame([dict(rule=k,**{a:(score(x)-base)[v].mean() for a,v in S.items()}) for k,x in V.items()]).sort_values('top<=2020',ascending=False)
print('\nADAPTIVE: variants',len(Z),'| difference vs fixed +20%, chosen on top<=2020');print(Z.head(12).round(2).to_string(index=False))
lower=Z[~Z.rule.str.contains(r'\+30%|sqrt')];print('\nbest that only LOWER the target');print(lower.head(12).round(2).to_string(index=False))
print('\nbest volatility-scaled');print(Z[Z.rule.str.contains('sqrt')].head(6).round(2).to_string(index=False))
print('share beating +20%:',{a:f'{(Z[a]>0).mean()*100:.0f}%' for a in S},'positive in all four:',int((Z[list(S)]>0).all(axis=1).sum()));print(Z[(Z[list(S)]>0).all(axis=1)].round(2).to_string(index=False))
print('rank corr early top vs late top',round(Z['top<=2020'].corr(Z['top 2021+'],method='spearman'),2))
Z.to_csv('move_variants.csv',index=False)
# luck: shuffle whole months of signs against trades and keep the best early gain of the same single-sign family
def ci(x,v):
    d=pd.DataFrame(dict(e=pd.Series(eps([f'{i}_{j} {a.date()}' for j,(i,a) in enumerate(zip(T.t[v],T.din[v]))])).values,x=x[v][np.argsort(T.din[v].values,kind='stable')])).groupby('e').x.agg(['sum','count']).values;z=d[rng.integers(0,len(d),(3000,len(d)))].sum(1);return np.percentile(z[:,0]/z[:,1],[5,95]).round(1)
print('\n90% ranges for the leaders, difference vs +20%');
for k in list(Z.rule.head(3))+list(lower.rule.head(2))+list(Z[Z.rule.str.contains('sqrt')].rule.head(1)): print(k,{a:ci(score(V[k])-base,v).tolist() for a,v in S.items()})
# model, walk-forward by year on all earlier trades
print('\nMODEL forecasts the peak gain, refit each year on trades closed before it')
F0=SIG;pred={m:np.full(n,np.nan) for m in('ridge','trees','ridge+5d','trees+5d')};X=T[SIG+LATER].fillna(T[SIG+LATER].median())
for y in range(2014,2027):
    a=(T.din+pd.Timedelta(days=35)<f'{y}-01-01').values;b=(T.din.dt.year==y).values
    if b.sum()==0: continue
    for m in pred:
        f=F0+([c for c in LATER if c.endswith('5')] if '5d' in m else [])
        M=make_pipeline(StandardScaler(),RidgeCV(np.logspace(0,4,9))) if 'ridge' in m else GB(max_depth=2,max_iter=80,learning_rate=.05,min_samples_leaf=25,random_state=0)
        M.fit(X[f][a],np.minimum(T.mfe[a],40));pred[m][b]=M.predict(X[f][b])
for m,p in pred.items():
    ok=~np.isnan(p);o=[m.ljust(9)]
    for k,v in S.items():
        d=v.values&ok;e=d&((T.mfe<10)|(T.mfe>=20)).values;t=np.where(p<np.nanmedian(p[T.early.values&ok]),.10,.20);x=score(play(t,5 if '5d' in m else 0))-base;t2=np.clip(np.nan_to_num(p,nan=20)/100,.05,.4);x2=score(play(t2,5 if '5d' in m else 0))-base
        o.append(f'{k} n{d.sum()} AUC {auc(T.mfe[e]>=20,p[e]):.2f} low forecast->10% {x[d].mean():+.1f}, target=forecast {x2[d].mean():+.1f}')
    print(' | '.join(o))
