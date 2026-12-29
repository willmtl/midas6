"""QQQ wheel after assignment, REAL end-of-day bids (sell at bid, hold to expiry), 2011-2025. Rules fixed before running.
Expiry nearest 30 days (20-45). First put: 0.30 delta. T-bill interest on cash, dividends on shares, $0.65/contract, 1c/share.
usage: real.py OPT_DIR ndx.csv vxn.csv tb.csv OUT_DIR"""
import sys, glob, numpy as np, pandas as pd, pyarrow.parquet as pq
from concurrent.futures import ProcessPoolExecutor
OPT,NDX,VXN,TB,OUT=sys.argv[1:6]; COM=.0065; SH=.01
def year(f):
    c=['expiration','strike','type','bid','ask','date','delta']; o=[]
    for b in pq.ParquetFile(f).iter_batches(300000,columns=c):
        d=b.to_pandas(); d['date']=pd.to_datetime(d.date); d['expiration']=pd.to_datetime(d.expiration)
        for k in ('strike','bid','ask','delta'): d[k]=d[k].astype(float)
        n=(d.expiration-d.date).dt.days; o.append(d[n.between(20,45)&(d.bid>0)&(d.ask>d.bid)])
    d=pd.concat(o); n=(d.expiration-d.date).dt.days
    d['gap']=(n-30).abs(); d=d[d.gap==d.groupby('date').gap.transform('min')]
    d=d[d.expiration==d.groupby('date').expiration.transform('min')]
    d=d[(d.ask-d.bid)<=np.maximum(.25*(d.ask+d.bid)/2,.10)]; return d.drop(columns='gap')
def ser(p): 
    s=pd.read_csv(p,index_col=0,parse_dates=[0]).iloc[:,0]; return pd.to_numeric(s,errors='coerce').dropna()
def build():
    with ProcessPoolExecutor(3) as ex: o=pd.concat(ex.map(year,sorted(glob.glob(OPT+'/options_*.parquet'))))
    u=pd.read_parquet(OPT+'/underlying_prices.parquet'); u['date']=pd.to_datetime(u.date); u=u.set_index('date').sort_index()
    u=u[['close','dividend_amount']].astype(float); ch={}
    for (dt,ty),g in o.groupby(['date','type']):
        g=g.sort_values('strike'); e=ch.setdefault(dt,{}); e['exp']=g.expiration.iloc[0]
        e[ty.lower()[0]]=(g.strike.values,g.bid.values,g.delta.values)
    return u,ch
def pick(ch,ty,K,S):                       # nearest listed strike; reject quotes under parity floor
    q=ch.get(ty); 
    if q is None: return None
    i=np.argmin(abs(q[0]-K)); k,b=q[0][i],q[1][i]
    if abs(k-K)>.02*S or b<max((k-S) if ty=='p' else (S-k),0)-.01*S or b<=COM: return None
    return k,b-COM
class M:
    def __init__(s,u,ch):
        s.u,s.ch=u,ch; s.c=u.close; s.ix=u.index; s.pos={d:i for i,d in enumerate(s.ix)}; s.cv=u.close.values
        s.dv=u.dividend_amount.cumsum().values; r=ser(TB).reindex(s.ix,method='ffill').fillna(0).values/100; s.r=r
        n=ser(NDX); m=n.rolling(200).mean(); v=ser(VXN)
        f=pd.DataFrame({'below200':n<m,'falling200':m.pct_change(21)<0,'dd10':n/n.rolling(252).max()<.9,'dd20':n/n.rolling(252).max()<.8,'drop5d':n.pct_change(5)<-.03,'ivrank80':v.rolling(252).rank(pct=True).reindex(n.index,method='ffill')>=.8})
        f['bear']=f.below200&f.falling200; s.f=f.shift(1).reindex(s.ix,method='ffill').fillna(False).astype(bool)   # yesterday's signal
    def end(s,i):
        e=s.ch.get(s.ix[i]); 
        if e is None: return None
        j=s.ix.searchsorted(e['exp'],side='right')-1
        return j if j>i and j<len(s.ix)-1 and (e['exp']-s.ix[j]).days<=3 else None
    def first(s,i):
        q=s.ch[s.ix[i]].get('p')
        if q is None: return None
        k=np.argmin(abs(abs(q[2])-.30)); return None if abs(abs(q[2][k])-.30)>.08 else (q[0][k],q[1][k]-COM)
    def step(s,i,j,act,K0):                 # P&L per share i->j starting with shares worth S
        S,E=s.cv[i],s.cv[j]; g=np.exp(s.r[i]*(j-i)/252)-1; e=s.ch[s.ix[i]]; div=s.dv[j]-s.dv[i]
        if act=='hold': return E-S+div,None
        ty,K={'call_now':('c',S),'call_old':('c',max(K0,S)),'put_now':('p',S),'put_old':('p',K0)}[act]
        q=pick(e,ty,K,S)
        if q is None: return (E-S+div,None) if ty=='c' else None
        k,b=q
        if ty=='c': return min(E,k)-S+div+b*(1+g),(k,b)
        return b*(1+g)-max(k-E,0)+S*g-SH,(k,b)
ACT=('hold','call_now','call_old','put_now','put_old')
def events(m):
    rows=[]
    for i in range(len(m.ix)):
        j=m.end(i)
        if j is None or (q:=m.first(i)) is None: continue
        K0,p0=q; S=m.cv[j]
        if S+p0>=K0: continue
        a=m.end(j)
        if a is None: continue
        r=dict(date=m.ix[j],entry=m.ix[i],K0=K0,S=S,loss=(S+p0-K0)/K0*100,mkt=(m.cv[a]/S-1)*100,**m.f.iloc[j].to_dict()); ok=True
        for x in ACT:
            t=m.step(j,a,x,K0)
            if t is None: ok=False; break
            r[x]=t[0]/K0*100
            if x=='call_now' and t[1]: r['covers']=t[1][1]/K0*100>=-r['loss']; r['prem']=t[1][1]/K0*100
        if ok and 'covers' in r: rows.append(r)
    return pd.DataFrame(rows)
def account(m,rule,start,stop):             # one account, one position at a time
    V=1.;i=start;K0=None;long=False;eq=[(m.ix[i],V)];nl=ns=0
    while i<stop:
        j=m.end(i); 
        if j is None: i+=1; continue
        if long and m.cv[i]>=K0: long=False
        S,E=m.cv[i],m.cv[j]
        if not long:
            q=m.first(i)
            if q is None: i+=1; continue
            g=np.exp(m.r[i]*(j-i)/252)-1; k,b=q; V*=1+(b*(1+g)-max(k-E,0))/k+g
            if E<k: long=True;K0=k
        else:
            nl+=1; a=rule(m,i,K0); t=m.step(i,j,a,K0) or m.step(i,j,'hold',K0); V*=1+t[0]/S; ns+=t[1] is not None
            if t[1] and a.startswith('call') and E>t[1][0]: long=False
            if t[1] and a.startswith('put') and E>=t[1][0]: long=False
        i=j; eq.append((m.ix[i],V))
    s=pd.Series(dict(eq)); y=(s.index[-1]-s.index[0]).days/365.25
    return dict(cagr=(s.iloc[-1]**(1/y)-1)*100,dd=(s/s.cummax()-1).min()*100,long=nl,sold=ns)
def covers(m,i,K0):
    q=pick(m.ch[m.ix[i]],'c',m.cv[i],m.cv[i]); return 'call_now' if q and q[1]>=K0-m.cv[i] else 'hold'
def rules(sig): return {'hold':lambda m,i,K:'hold','call now':lambda m,i,K:'call_now','call old strike':lambda m,i,K:'call_old','put now':lambda m,i,K:'put_now','put old strike':lambda m,i,K:'put_old',
  f'{sig}: call now, else hold':lambda m,i,K:'call_now' if m.f[sig].values[i] else 'hold', 'bear: call now, else hold':lambda m,i,K:'call_now' if m.f.bear.values[i] else 'hold','premium covers: call now, else hold':covers}
def ci(x,d):
    g=x.groupby(d.dt.to_period('Q').values).agg(['sum','count']).values; z=np.random.default_rng(0).integers(0,len(g),(3000,len(g))); t=g[z].sum(1); return np.percentile(t[:,0]/t[:,1],[5,95]).round(1),len(g)
if __name__=='__main__':
    m=M(*build()); e=events(m); e.to_csv(OUT+'/real_assignments.csv',index=False); sig=sys.argv[6]
    print('chains',len(m.ch),min(m.ch).date(),max(m.ch).date(),'underwater assignments',len(e),e.date.min().date(),e.date.max().date())
    seg={'ALL':e.S>0,'covers':e.covers,'not covers':~e.covers,'fell>5':e.mkt<-5,'fell 2-5':e.mkt.between(-5,-2),'sideways':e.mkt.between(-2,2),'rose 2-5':e.mkt.between(2,5),'rose>5':e.mkt>5}
    for k in ('below200','falling200','bear','dd10','dd20','drop5d','ivrank80'): seg[k]=e[k]; seg['not '+k]=~e[k]
    for y in range(2011,2026): seg[f'bear {y}']=e.bear&(e.date.dt.year==y)
    R=[]
    for k,q in seg.items():
        s=e[q]
        if len(s)<8: continue
        o=dict(seg=k,n=len(s),loss=s.loss.mean(),prem=s.prem.mean())
        for a in ACT: o[a]=s[a].mean()
        for a in ACT[:3]: o['ok_'+a]=(s[a]+s.loss>=0).mean()*100; o['p5_'+a]=s[a].quantile(.05)
        for a in ACT[1:3]: o['ci_'+a],o['q']=ci(s[a]-s.hold,s.date)
        R.append(o)
    pd.set_option('display.width',320,'display.max_columns',50); print(pd.DataFrame(R).round(1).to_string(index=False))
    i0=m.ix.searchsorted(min(m.ch)); iN=len(m.ix)-1
    for nm,a,b in (('2011-2025',i0,iN),('2011-2018',i0,m.ix.searchsorted(pd.Timestamp('2018-12-31'))),('2019-2025',m.ix.searchsorted(pd.Timestamp('2019-01-02')),iN)):
        print('\n== one account,',nm,'21 start days: median [min..max] CAGR, median max drawdown'); base=None
        for k,ru in rules(sig).items():
            z=pd.DataFrame([account(m,ru,a+o,b) for o in range(21)])
            if base is None: base=z.cagr
            print(f"{k:38s} {z.cagr.median():5.1f} [{z.cagr.min():5.1f}..{z.cagr.max():5.1f}] dd {z.dd.median():6.1f}  beats hold in {(z.cagr>base).sum():2d}/21  months long {z.long.median():.0f} sold {z.sold.median():.0f}")
        w=m.u.iloc[a:b]; tr=(w.close.pct_change()+w.dividend_amount/w.close.shift()).fillna(0).add(1).cumprod(); y=(w.index[-1]-w.index[0]).days/365.25
        print('buy and hold QQQ',round((tr.iloc[-1]**(1/y)-1)*100,1),'dd (daily)',round((tr/tr.cummax()-1).min()*100,1))
