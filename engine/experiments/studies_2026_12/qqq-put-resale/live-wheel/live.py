"""Live QQQ wheel rules (engine/live/wheel_live.py) on real bids/asks from 2011; only the after-assignment step changes.
Signal at close d, fill next close (put bid / buyback ask); after a worthless expiry the new put fills the same close (exp_same)."""
import sys; sys.argv=['x','/home/user/data/opt/qqq','../data/ndx.csv','../data/vxn.csv','../data/tb.csv','out']; sys.path.insert(0,'/home/user/work')
import iterate as t, pickle, numpy as np, pandas as pd
G=pickle.load(open('out/chains.pkl','rb')); IX=G['ix']; C=G['c']; DV=G['dv']; R=G['r']; CH=G['ch']; N=len(IX)
def px(p): u=pd.read_parquet(p); u['date']=pd.to_datetime(u.date); return u.set_index('date').sort_index().astype({k:float for k in('open','close','adjusted_close')})
q,s=px('/home/user/data/opt/qqq/underlying_prices.parquet'),px('/home/user/data/spy_px.parquet')
ema=lambda x,n:x.ewm(span=n,adjust=False,min_periods=n).mean()
c=q.adjusted_close; o=q.open*c/q.close; r,rm=c.pct_change(),s.adjusted_close.pct_change().reindex(c.index)
res=r-(r.rolling(60).cov(rm)/rm.rolling(60).var()).shift(1)*rm; eqv=np.log((1+res).clip(lower=1e-6)).fillna(0).cumsum(); dd=np.exp(eqv-eqv.rolling(60).max())-1
risk=np.sqrt(ema(res.clip(upper=0)**2,14))+(-dd).clip(lower=0)*.10; srt=ema((ema(res,14)/risk).where(risk>1e-8,0.).where(risk.notna()),3)
at=lambda z:IX.searchsorted(pd.Timestamp(z))
SIG=((c<ema(c,50))&(srt<0)&(c<o)).reindex(IX).values
d=IX.day.values; m=IX.month.values%3; nv=np.where(IX.year<2020,1,11); BLK=((m==1)&(d>=10))|((m==2)&(d<=2))|((m==2)&(d>=nv)&(d<=nv+15))   # approximate mega-cap reporting windows
def pick(i,ty,delta,floor=None):
    e=CH.get(IX[i]); 
    if not e: return None
    x=[(abs((k-IX[i]).days-7),k) for k in e if ty in e[k]]
    if not x or min(x)[0]>3.5: return None
    ex=min(x)[1]; k,b,a,dl=e[ex][ty]; ok=(b>0)&(a-b<=.1*(a+b)/2+.05)&(abs(abs(dl)-delta)<=.1)
    if floor is not None: ok=(b>0)&(k>=floor)
    if not ok.any(): return None
    j=np.where(ok,k if floor is not None else abs(abs(dl)-delta),1e9).argmin()
    return dict(ty=ty,k=k[j],ex=ex,px=b[j],tv=0.)
def quote(i,op):
    x=CH.get(IX[i],{}).get(op['ex'],{}).get(op['ty'])
    if x is None: return None
    j=np.searchsorted(x[0],op['k']-1e-4); return (x[1][j],x[2][j]) if j<len(x[0]) and abs(x[0][j]-op['k'])<1e-3 else None
def run(mode,skip,i0,i1,intr=False):
    cash,sh,op,K0,eq,todo,na,nc,log=1.,0.,None,None,[],None,0,0,[]
    for i in range(i0,i1):
        S=C[i]
        if i>i0: cash=cash*(1+R[i])+sh*DV[i]
        def fill(ty):
            nonlocal cash,op,nc
            f=pick(i,ty,.20 if ty=='p' else .50)
            if f and ty=='c' and mode=='floor' and f['k']<K0: f=pick(i,ty,.5,floor=K0)
            if f: f['n']=sh if ty=='c' else cash/f['k']; f['spot']=S; f['i']=i; cash+=f['n']*(f['px']-t.COM); op=f; nc+=ty=='c'
        if todo and op is None or todo=='roll':                       # orders flagged on yesterday's close
            if todo=='roll':
                x=quote(i,op)
                if x: cash-=op['n']*(x[1]+t.COM); op=None; fill('p')
            elif todo=='sell': cash+=sh*(S-t.SH); sh=0.
            elif (todo=='c')==(sh>0): fill(todo)
        todo=None; xp=False
        if op and op['i']<i and (i+1>=N or IX[i+1]>op['ex']):
            if op['ty']=='p' and S<op['k']: cash-=op['n']*op['k']; sh=op['n']; K0=op['k']-op['px']; na+=1; log.append(IX[i])
            elif op['ty']=='c' and S>op['k']: cash+=op['n']*op['k']; sh=0.
            else: xp=op['ty']=='p'
            op=None
        if op is None:
            if sh>0:
                if mode=='recover' and S>=K0 or mode=='dump': todo='sell'
                elif mode=='always' or (mode in('live','floor') and SIG[i]): todo='c'
            elif not(skip and BLK[i]):
                if xp: fill('p')
                else: todo='p'
        elif op['ty']=='p' and op['i']<i and S<op['spot']:
            x=quote(i,op)
            if x and x[1]<op['px'] and i+1<N and IX[i+1]<op['ex'] and not (i+2<N and IX[i+2]>op['ex']): todo='roll'
        v=0
        if op:
            it=max((op['k']-S) if op['ty']=='p' else (S-op['k']),0); x=quote(i,op)
            if x: op['tv']=max(sum(x)/2-it,0)
            v=op['n']*(it+(0 if intr else op['tv']))
        eq.append(cash+sh*S-v)
    return np.array(eq),na,nc,log
if __name__=='__main__':
    P={'2011-19':(at('2011-04-01'),at('2020-01-01')),'2020-25':(at('2020-03-02'),N)}
    print('signal days share',{k:round(SIG[a:b].mean(),3) for k,(a,b) in P.items()},'blocked',{k:round(BLK[a:b].mean(),2) for k,(a,b) in P.items()})
    x=t.stats(run('live',0,*P['2020-25'],intr=True)[0],G,*P['2020-25']); print('check vs log 29.09/1.53/-13.77 (to Dec 2026):',{k:round(float(v),2) for k,v in x.items()})
    for k,(a,b) in P.items():
        print('\n',k,'QQQ',{z:round(float(v),2) for z,v in t.stats(t.bh(G,a,b),G,a,b).items()})
        for skip in (0,1):
            for mode in ('live','floor','always','recover','never','dump'):
                e,na,nc,L=run(mode,skip,a,b); st=t.stats(e,G,a,b); z=[t.stats(run(mode,skip,a+j,b)[0],G,a+j,b) for j in range(5,250,20)]
                print(f"skip{skip} {mode:8s} {st['cagr']:5.1f} {st['sharpe']:5.2f} {st['dd']:6.1f} assigned {na:2d} calls {nc:3d} | other starts CAGR {np.percentile([w['cagr'] for w in z],[0,50,100]).round(1)} Sharpe {np.percentile([w['sharpe'] for w in z],[0,50,100]).round(2)}")
    rows=[]
    for i in range(at('2011-04-01'),N-1):                             # path-free: what the 0.50 call adds to held shares
        f=pick(i+1,'c',.5); 
        if not f: continue
        j=IX.searchsorted(f['ex'],side='right')-1
        if j>=N-1: continue
        rows.append((IX[i],bool(SIG[i]),(f['px']-t.COM-max(C[j]-f['k'],0))/C[i+1]*100,(C[j]/C[i+1]-1)*100))
    E=pd.DataFrame(rows,columns=['d','sig','call','qqq']); rng=np.random.default_rng(0)
    for nm,g in (('2011-19',E[E.d<'2020']),('2020-25',E[E.d>='2020'])):
        for sg in (True,False):
            y=g[g.sig==sg]; w=y.groupby(y.d.dt.to_period('M')).call.agg(['sum','count']).values; z=w[rng.integers(0,len(w),(3000,len(w)))].sum(1)
            print(nm,'signal' if sg else 'other ',len(y),'days',len(w),'months; call adds % of spot per week',round(y.call.mean(),3),'90%',np.percentile(z[:,0]/z[:,1],[5,95]).round(2),'QQQ move',round(y.qqq.mean(),2))
