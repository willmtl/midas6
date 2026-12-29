"""4% rule: saved point-in-time trades. usage: swing_test.py MIDAS6 PX.pkl SIGNALS RES.pkl DTB3"""
import sys,numpy as np,pandas as pd
R,px,sg,rs,tb=sys.argv[1:6];T=pd.read_csv(R+'/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out','day']);T=T[T.entry=='pullback10'].sort_values('d_in').reset_index(drop=True)
X=pd.read_pickle(px);S=pd.read_pickle(sg);z=pd.read_pickle(rs);RR,D=z['RR'],z['D'];D=D[D>='2017-01-03'];rf=pd.read_csv(tb,parse_dates=['observation_date']).set_index('observation_date').DTB3.astype(float).dropna().reindex(D,method='ffill').values/25200
T=T[(T.d_out<=D[-1])];sp=X['SPY'];spr=sp.a.pct_change().reindex(D).fillna(0).values;ab=(sp.a>sp.a.rolling(200).mean()).shift().reindex(D).fillna(False).values.astype(bool)
def path(t,a,b,r):
    n=b-a+1
    if t in X:
        x=X[t].reindex(D[a:b+1])
        if x.a.notna().all():
            q=np.r_[x.a.iloc[0]/x.o.iloc[0]-1,x.a.pct_change().values[1:]];q[-1]=(1+r)/np.prod(1+q[:-1])-1
            if abs(q[-1])<.6: return q
    return np.full(n,(1+r)**(1/n)-1)
def book(ok,early=None):
    pnl=np.zeros(len(D));use=np.zeros(len(D));open_=[];n=0;straight=0
    for i,t in T.iterrows():
        a,b=D.searchsorted(t.d_in),D.searchsorted(t.d_out);open_=[x for x in open_ if x>=a]
        if not ok[i] or len(open_)>=5: continue
        p=path(t.t,a,b,t.r-.001)
        if early is not None:
            h=np.flatnonzero(early[a:b-1])
            if h.size: b=a+h[0]+1;p=p[:b-a+1]
        open_.append(b);pnl[a:b+1]+=.2*p;use[a:b+1]+=.2;n+=1
    return pnl,np.minimum(use,1),n
def st(r,m): x=r[m]-rf[m];e=np.cumprod(1+r[m]);return '%5.1f / %.2f / %5.1f'%(100*(e[-1]**(252/m.sum())-1),x.mean()/x.std()*252**.5,100*(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min())
Y=D.year;W={'2017-21':Y<=2021,'2022-25':Y>=2022,'all':Y>0};f=lambda r:' | '.join(st(r,m) for m in W.values())
al=np.ones(len(T),bool);p,u,n=book(al);free=1-u;print(f"{len(T)} trades, {n} taken; cash free mean {100*free.mean():.0f}% median {100*np.median(free):.0f}%\nCAGR / Sharpe / worst drop: 2017-21 | 2022-25 | all")
i0=z['D'].get_loc(D[0]);print('sleeve, spare cash in T-bills            ',f(p+free*rf));cs=p+free*np.where(ab,spr,rf);print('sleeve, spare cash as scanner says (SPY)  ',f(cs))
for nm,K in(('10 delta skip low gamma',(1,.10,0,'gex>1/3','bills')),('16 delta every day',(1,.16,0,'always','bills'))):
    a=np.zeros(len(D));b=np.zeros(len(D));w=np.zeros(len(D));acc=63000.;c=0
    for i,j,k,bd,r in RR[K][2]:
        i-=i0;j-=i0
        if i<0: continue
        a[j]+=r*free[i];b[j]+=r*free[i]*(not ab[i]);m=np.floor(acc*free[i]/(k*100));c+=m>0;w[j]+=r*k*100*m/acc
    print(f'+ {nm:24s} on all spare cash  ',f(p+free*rf+a));print(f'+ {nm:24s} only when not in SPY',f(cs+b));print(f'+ {nm:24s} whole puts, $63,000 ',f(p+free*rf+w),f'| {c} trades')
print('\nentry filter: skip the trade when the signal is on at the close before the buy | early exit: sell next close after the signal')
B=p+free*rf
for s in S:
    v=S[s].reindex(D).fillna(False).values.astype(bool);on=np.array([v[max(D.searchsorted(d)-1,0)] for d in T.d_in]);g=T.r.values
    out=[]
    for m in(T.d_in.dt.year<=2021,T.d_in.dt.year>=2022):
        k,o=g[m&~on],g[m&on];out.append('kept %3d %+5.1f%%, skipped %3d %+5.1f%%'%(len(k),100*k.mean() if len(k) else 0,len(o),100*o.mean() if len(o) else 0))
    p1,u1,_=book(~on);p2,u2,_=book(al,v);print(f'{s:17s}',' | '.join(out));print('    skip      ',f(p1+(1-u1)*rf));print('    early exit',f(p2+(1-u2)*rf))
a=np.zeros(len(D));w=np.zeros(len(D));c=0
for i,j,k,bd,r in RR[(1,.10,0,'gex>1/3','bills')][2]:
    i-=i0;j-=i0
    if i<0 or ab[i]: continue
    a[j]+=r*free[i];m=np.floor(200000*free[i]/(k*100));w[j]+=r*k*100*m/200000;c+=m>0
n=(a!=0).sum();print('\nputs only when spare cash is not in SPY: nights',n,'t %.1f'%(a.mean()/a.std()*len(a)**.5),'worst %.2f%%'%(100*a.min()),'| whole puts on $200,000:',f(cs+w),f'{c} trades');print('without 2020:',f(np.where(Y==2020,rf,cs)),'->',f(np.where(Y==2020,rf,cs+a)));print('SPY close then',round(float(sp.c.iloc[-1]),2))
