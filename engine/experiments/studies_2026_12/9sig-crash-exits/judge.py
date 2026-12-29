from variants import *
R=pd.read_pickle('grid.pkl'); TT={id(w):trends(w) for w in (new,old)}
ok=R[(R.train_d>=-50)&(R.old_d>=-50)]
s=(ok.train_c+ok.old_c)/2; p3=s.idxmax(); print('ROUND2 pick: best avg CAGR over 1972-88 & 1989-2009, dd>=-50 in both:',p3); print(R.loc[s.sort_values(ascending=False).index[:6]].round(2).T.to_string())
P={'P1':('ema5',.3,1,'bonds'),'P2':('ema5',None,1.5,'bonds'),'P3':p3}
def bh(w,a,b):
    q=w.q.loc[a:b].copy(); q.iloc[0]=0; return (1+q).cumprod()
def sig9(w,a,b,rule='split',**k):
    sv={n:getattr(bt,n) for n in ('idx','bond','rb','QE','DEC')}
    bt.idx,bt.bond,bt.rb,bt.QE=w.ix,w.b,w.rb,w.QE; bt.DEC=w.ME&(w.ix.month==12)
    A,M=band(w,39,.1)>0,mom(w)>0; e=bt.leg_run([A,M],w.t,a,b,spike=False,**k)
    for n,v in sv.items(): setattr(bt,n,v)
    return e
EQ={}
for p,(w,a,b) in PER.items():
    print('\n',p,a,b); D={'QQQ/index':bh(w,a,b),'9Sig split':sig9(w,a,b)}
    for n,g in P.items():
        D[n]=run(w,expo(w,TT[id(w)],g),a,b,g[3]); D[n+' 20bp']=run(w,expo(w,TT[id(w)],g),a,b,g[3],cost=.002)
    D['9Sig split 20bp']=sig9(w,a,b,cost=.002); EQ[p]=D
    for n,e in D.items(): print(f'{n:18}',' '.join(f'{v:7.2f}' for v in st(w,e)))
print('\nfresh start 2000-03-24, 10y and to low')
a,b='2000-03-24','2010-03-24'
for n,e in {'QQQ':bh(new,a,b),'9Sig split':sig9(new,a,b),**{n:run(new,expo(new,TT[id(new)],g),a,b,g[3]) for n,g in P.items()}}.items(): print(n,'x%.2f'%e.iloc[-1],'dd %.1f'%((e/e.cummax()-1).min()*100))
print('\nblock bootstrap (63d) vs QQQ: 90% range of Sharpe diff and CAGR diff')
rng=np.random.default_rng(1)
for p in ('hold','old'):
    w=PER[p][0]; X=pd.DataFrame({n:EQ[p][n].pct_change() for n in ('QQQ/index','9Sig split','P1','P2','P3')}).dropna(); f=w.rb.reindex(X.index).values; v=X.values; N=len(v); k=N//63+1
    S=[];C=[]
    for _ in range(3000):
        j=((rng.integers(0,N,k)[:,None]+np.arange(63))%N).ravel()[:N]; z=v[j]; ex=z-f[j,None]; S.append(ex.mean(0)/ex.std(0)*252**.5); C.append(np.exp(np.log1p(z).mean(0)*252)-1)
    S=np.array(S);C=np.array(C)
    for i,n in enumerate(X.columns[1:],1):
        d=S[:,i]-S[:,0]; c=C[:,i]-C[:,0]; print(p,n,'dSharpe',np.percentile(d,[5,50,95]).round(2),'P>0',(d>0).mean().round(2),'| dCAGR',(100*np.percentile(c,[5,50,95])).round(1),'P>0',(c>0).mean().round(2))
g=P['P3']; e=expo(new,TT[id(new)],g); print('P3 exposure now',e[-1],'trend',TT[id(new)]['ema5'][-5:]); print('hold avg exposure',{n:round(expo(new,TT[id(new)],q)[idx>='2010'].mean(),2) for n,q in P.items()})
