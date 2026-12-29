import sys; src=open('/tmp/work/skew.py').read().split("v=slice(220")[0]; exec(src)
fr=pd.read_csv('/tmp/out/free.csv',index_col=0,parse_dates=True); (l,_),(s,_)=band(.5e-4); (l1,_),(s1,_)=band(1e-4)
G=pd.DataFrame({'l':l,'s':s,'l1':l1,'s1':s1,'mult':mult},idx)
for n,(a,b) in LE.items(): G['a_'+n]=np.broadcast_to(a,D).astype(float); G['b_'+n]=np.broadcast_to(b,D).astype(float)
G=G.join(pd.DataFrame({'free':fr.free.shift(),'wheel':fr.wheel,'stack':stk}),how='inner').dropna(); h=G.index<'2023'; print(len(G),G.index[0].date(),G.index[-1].date())
f=lambda r:'%5.1f %5.2f %6.1f'%(CG(r)*100,S(r),DD(r)*100); p=lambda r:f(r)+' | '+f(r[h])+' | '+f(r[~h])+' | worst day %.2f'%(r.min()*100)
want=.3*G['mult'].values/3; use=np.minimum(want,G.free.values); T=G['wheel'].values; K=G['stack'].values; tr_=((G.l!=0)|(G.s!=0)).values
print('trade days %d, share with full cash %.0f%%, with under 1%% of account free %.0f%%, avg wanted %.1f%% got %.1f%%'%(tr_.sum(),(use>=want-1e-9)[tr_].mean()*100,(G.free.values<.01)[tr_].mean()*100,want[tr_].mean()*100,use[tr_].mean()*100))
bad=np.argsort(K)[:15]; print('stack worst 15 days: avg free cash %.1f%%'%(G.free.values[bad].mean()*100))
print('CAGR Sharpe DD: all | 2020-22 | 2023-25'); print('wheel alone        ',p(T)); print('stack alone        ',p(K))
for n in LE:
    raw=G['a_'+n].values*G.l.values+G['b_'+n].values*G.s.values; x=use*raw; x1=use*(G['a_'+n].values*G.l1.values+G['b_'+n].values*G.s1.values); w_=want*raw
    print(f'\n{n}: trade alone free-cash',p(x),'| 1bp',f(x1)); print('   wheel+',p(T+x)); print('   stack+',p(K+x),'  1bp',f(K+x1)); print('   stack+ if cash unlimited',p(K+w_))
    print('   stack worst 15: %+.2f%% (unlimited %+.2f%%)'%(x[bad].mean()*100,w_[bad].mean()*100),'trade sum without best 5%% of days %.1f%% of %.1f%%'%(np.sort(x[x!=0])[:-max(1,int(.05*(x!=0).sum()))].sum()*100,x.sum()*100))
rg=np.random.default_rng(1); N=len(G); ix=(rg.integers(0,N,(3000,N//20+1))[:,:,None]+np.arange(20)).reshape(3000,-1)[:,:N]%N; q=lambda a:a[ix].mean(1)/a[ix].std(1)*252**.5
for n in ('both sides equal','long only','long full, short half','200d trend: other side half'):
    x=use*(G['a_'+n].values*G.l.values+G['b_'+n].values*G.s.values); d=q(K+x)-q(K); print(n,'stack Sharpe gain, 95% range',np.percentile(d,[2.5,50,97.5]).round(2))
