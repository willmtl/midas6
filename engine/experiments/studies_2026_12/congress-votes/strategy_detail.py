import sys,io,contextlib
sys.path.insert(0,'/data/studies/congress-votes');sys.argv=['x','/data/studies/congress-votes/all_votes_and_decisions.csv','/home/user/px/big_bil.csv','/tmp']
__file__='/data/studies/congress-votes/strategy_search.py'
exec(open(__file__).read().split('if __name__')[0])
f=lambda s:{k:round(float(v),2) for k,v in s.items()}
def sel(k,c): return E0[KIND[k].values&COND[c].values].sort_values('e')
C=[('committee approval','no filter',-1,10,'long only'),('Senate passage','no filter',-1,40,'long only'),('House passage','no filter',-1,3,'long and short'),('any floor vote','stock moved the implied way',-1,40,'sector hedged'),('final agreement','no filter',1,20,'sector hedged'),('final agreement','no filter',1,20,'long only'),('any floor vote','no filter',1,20,'long and short')]
for k,c,d,h,l in C:
    S=sel(k,c)
    for idle in ['BIL','SPY']:
        r,g,tr,w=run(S,d,h,l,idle,detail=True); print(k,'|',c,'|',d,h,l,'| idle',idle,'TRAIN',f(stat(r,s0,SPLIT)),'TEST',f(stat(r,SPLIT,T)))
    r,g,tr,w=run(S,d,h,l,detail=True)
    x=r[SPLIT:]-cash[SPLIT:];m=spy[SPLIT:]-cash[SPLIT:];b=np.cov(x,m)[0,1]/m.var();al=x-b*m
    bl=rng.integers(0,len(x)-21,(2000,len(x)//21));bs=np.array([np.concatenate([x[i:i+21] for i in q]) for q in bl]);sh=bs.mean(1)/bs.std(1)*252**.5
    print('   test beta',round(b,2),'alpha/yr',round(al.mean()*25200,2),'t',round(al.mean()/al.std()*len(al)**.5,2),'Sharpe 90% CI',np.percentile(sh,[5,95]).round(2),'cost 30bp test',f(stat(run(S,d,h,l,cost=.003)[0],SPLIT,T))['sharpe'])
    # P&L by law in test: trade-level hold return * weight approx .1
    P=S.assign(pnl=[10*(px[t].values[min(e+h,T-1)]/px[t].values[e]-1)*i*d if e<T-1 and not(l=='long only' and i*d<0) else np.nan for t,e,i in zip(S.stock,S.e,S.implied)]).dropna(subset=['pnl'])
    P=P[P.e>=SPLIT].drop_duplicates(['stock','e']);q=P.groupby('law').pnl.sum().sort_values()
    print('   test trades',len(P),'laws',len(q),'worst',q.head(4).round(1).to_dict(),'best',q.tail(5).round(1).to_dict(),'sum',round(q.sum(),1),'ex best 3',round(q.iloc[:-3].sum(),1))
    if k in('Senate passage','final agreement'): print('   by stock',P.groupby('stock').pnl.sum().sort_values().round(1).iloc[np.r_[0:4,-6:0]].to_dict())
