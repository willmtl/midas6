"""Portfolios. Signal at close t, trade at close t+1. 10 bps per dollar traded. Drifting weights."""
import urllib.request,itertools
from earnlib import *
X,ks=react();EL=(DV>50e6)&R.rolling(120).count().ge(110)&A.notna()
Rn=R.fillna(0).values;rqv=rq.fillna(0).values;n=len(idx);K=len(eq);ROI=K;CASH=K+1
r=json.load(urllib.request.urlopen(urllib.request.Request('https://query1.finance.yahoo.com/v8/finance/chart/%5EIRX?period1=1230768000&period2=1798500000&interval=1d',headers={'User-Agent':'Mozilla/5.0'})))['chart']['result'][0]
irx=pd.Series(r['indicators']['quote'][0]['close'],pd.to_datetime(r['timestamp'],unit='s').normalize());rf=(irx[~irx.index.duplicated()].reindex(idx).ffill().fillna(0)/100/252)
RR=np.column_stack([Rn,rqv,rf.values])
def sim(tg,cost=.001):
    """tg: {i: target weights decided at close i}; traded at close i+1"""
    w=np.zeros(K+2);w[CASH]=1;o=np.zeros(n);to=0
    for i in range(1,n):
        g=w@RR[i];w=w*(1+RR[i])/(1+g);t_=tg.get(i-1);c=0
        if t_ is not None:c=np.abs(t_-w)[:CASH].sum();w=t_.copy();to+=c
        o[i]=(1+g)*(1-c*cost)-1
    return pd.Series(o,idx),to
def st(s,a,b):
    s=s[a:b];e=s-rf[s.index];c=(1+s).cumprod();y=len(s)/252
    return dict(cagr=c.iloc[-1]**(1/y)-1,sh=e.mean()/e.std()*252**.5,dd=(c/c.cummax()-1).min())
TR=('2010-01-01','2017-12-31');TE=('2018-01-01','2026-12-31')
def basket(m,l=1.):
    w=np.zeros(K+2);j=np.flatnonzero(m);w[j]=l/len(j) if len(j) else 0
    return w
def rows(tg):
    s,to=sim(tg);return s,dict(TR=st(s,*TR),TE=st(s,*TE),turn=to/(n/252))
start=idx.searchsorted(pd.Timestamp('2009-12-31'))
def monthly(sc,N,gate,off=0):
    tg={}
    for i in range(start+off,n,21):
        v=sc[i];v=np.where(EL.values[i],v,np.nan)
        if gate and not ma_ok[i]:w=np.zeros(K+2);w[CASH]=1;tg[i]=w;continue
        ok=np.flatnonzero(~np.isnan(v))
        if len(ok)<N:continue
        m=np.zeros(K,bool);m[ok[np.argsort(-v[ok])[:N]]]=True;tg[i]=basket(m)
    return tg
ma_ok=(q>q.rolling(200).mean()).values
def cb(mask,n_,x=rq):
    r=R.where(mask,axis=0);z=rq.where(mask);XX=pd.DataFrame({k:z for k in R}).where(r.notna());ro=lambda a:a.rolling(n_,min_periods=int(n_*.28)).mean()
    m=ro(XX);b=(ro(r*XX)-ro(r)*m)/(ro(XX*XX)-m**2);return b,ro(r)-0*m,m
def scores():
    S={}
    for L in(60,120,250):
        d,rd,md=cb(rq<0,L);u,ru,mu=cb(rq>0,L)
        m=R.rolling(L,min_periods=int(L*.8));mq=rq.rolling(L).mean();b=(R.mul(rq,axis=0).rolling(L,min_periods=int(L*.8)).mean()-m.mean().mul(mq,axis=0)).div(rq.rolling(L).var(ddof=0),axis=0)
        S['updown_beta_gap',L]=(u-d).values;S['down_day_alpha',L]=(rd-b*md).values;S['low_down_beta',L]=(-d).values
        S['capture_ratio',L]=((ru.div(mu.replace(0,np.nan)))-(rd.div(md.replace(0,np.nan)))).values
    return S
def event(W,thr,H,kind,clean,mode,park='QQQ'):
    b,cor,_=beta(W);sr=A/A.shift(W)-1;Q=q/q.shift(W)-1;cap=sr.div(b.mul(Q,axis=0))
    base=EL&(b>=.7)&(cor>=.4)
    if clean:
        kn=pd.Series(eq,eq).isin(ks);base=base&~X.rolling(W).max().astype(bool);base=base.loc[:]&kn.values
    hold=np.zeros(K+2);hold[ROI if park=='QQQ' else CASH]=1
    tg={start:hold};i=start;c=cap.values;bs=base.values;Qv=Q.values
    while i<n-1:
        if Qv[i]<=thr:
            hu=bs[i]&(c[i]<=.5);nm=bs[i]&(c[i]>.5)&(c[i]<1.5);ov=bs[i]&(c[i]>=1.5);s=hu if kind=='held_up' else ov if kind=='over_fell' else nm
            if s.sum()>=5 and nm.sum()>=5:
                w=basket(s)
                if mode=='ls':w=basket(nm,.5)-basket(hu,.5);w[CASH]=1
                tg[i]=w;i+=H;tg[i]=hold;continue
        i+=1
    return {k:v for k,v in tg.items() if k<n}
if __name__=='__main__':
    out=[];B={}
    w=np.zeros(K+2);w[ROI]=1;B['QQQ']=rows({start:w})
    B['equal-weight list']=rows({i:basket(EL.values[i]) for i in range(start,n,21)})
    S=scores()
    for (nm,L),N,g in itertools.product(S,(10,20,50),(0,1)):s,z=rows(monthly(S[nm,L],N,g));out.append((nm,f'L{L} N{N} gate{g}',z,s))
    for W,thr,H,k,c in itertools.product((3,4),(-.03,-.04),(5,20),('held_up','over_fell','usual'),(0,1)):s,z=rows(event(W,thr,H,k,c,'long'));out.append(('drop:'+k,f'W{W} {thr} H{H} noearn{c}',z,s))
    for W,thr,H,c in itertools.product((3,4),(-.03,-.04),(5,20),(0,1)):s,z=rows(event(W,thr,H,'held_up',c,'ls','CASH'));out.append(('drop:long usual/short held-up',f'W{W} {thr} H{H} noearn{c}',z,s))
    pd.to_pickle((out,B),'data/port.pkl')
    f=lambda z:' | '.join(f"{p} cagr {z[p]['cagr']*100:5.1f}% sh {z[p]['sh']:.2f} dd {z[p]['dd']*100:.0f}%" for p in('TR','TE'))+f" turn {z['turn']:.1f}x"
    for k,(s,z) in B.items():print('BENCH',k,f(z))
    print(len(out),'variants');T=pd.DataFrame([(a,b,z['TR']['sh'],z['TE']['sh'],z['TE']['cagr']) for a,b,z,_ in out],columns=['fam','cfg','tr','te','tec'])
    print('rank corr train/test',T.tr.rank().corr(T.te.rank()).round(2));print(T.groupby('fam')[['tr','te','tec']].median().round(3))
    for fam,g in T.groupby('fam'):i=g.tr.idxmax();print('PICK',fam,out[i][1],f(out[i][2]))
    print('best by TEST (hindsight)');[print(' ',out[i][0],out[i][1],f(out[i][2])) for i in T.te.nlargest(3).index]
