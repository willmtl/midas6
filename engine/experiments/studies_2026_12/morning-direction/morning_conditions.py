"""Usage: python deep.py QQQ_5min.csv TQQQ_5min_new.csv out_dir
Conditions known at the entry time only. Discovery 2016-2020, holdout 2021 on."""
import sys, numpy as np, pandas as pd
def load(p,lev):
    d=pd.read_csv(p,parse_dates=['timestamp']); d['date']=d.timestamp.dt.normalize(); d['m']=d.timestamp.dt.hour*60+d.timestamp.dt.minute-570
    d=d[(d.m>=0)&(d.m<390)].drop_duplicates('timestamp')
    P={c:d.pivot(index='date',columns='m',values=c).reindex(columns=range(0,390,5)) for c in ['Open','High','Low','Close','Volume']}
    dc=P['Close'].ffill(axis=1)[385]; ok=(P['Close'].notna().sum(axis=1)>=76)&P['Open'][0].notna()&P['Close'][385].notna()
    o=P['Open'][0]; pc=dc.shift(); L=lambda x:np.log(x.div(o,axis=0))/lev
    vol=P['Volume'].fillna(0).cumsum(axis=1)
    return dict(C=L(P['Close'].ffill(axis=1))[ok],O=L(P['Open'].fillna(P['Close'].ffill(axis=1)))[ok],H=L(P['High'].fillna(P['Close'].ffill(axis=1)))[ok],Lo=L(P['Low'].fillna(P['Close'].ffill(axis=1)))[ok],
        gap=(np.log(o/pc)/lev)[ok],V=(vol/vol.shift().rolling(20,min_periods=15).mean())[ok],rc=(np.log(dc/pc)/lev)[ok])
A,B=load(sys.argv[1],1),load(sys.argv[2],3); D={k:pd.concat([A[k],B[k]]) for k in A}
C,O,H,Lo=D['C'],D['O'],D['H'],D['Lo']; idx=C.index; rc=D['rc'].fillna(0); px=rc.cumsum()
rv=rc.shift().rolling(20).std(); rvr=rv.rolling(252,min_periods=100).rank(pct=True)
trend=(px.shift()>px.shift().rolling(200).mean()).where(px.shift().rolling(200).mean().notna())
prev=rc.shift(); disc=idx<'2021-01-01'
def summ(k,x,c):
    n=int(k.sum())
    if n<30: return (n,np.nan,np.nan,np.nan)
    v=x[k]*1e4; return n,c[k].mean()*100,v.mean(),v.mean()/v.std(ddof=1)*n**.5
rows=[]; F={}
for t in (15,30,60,90,120):
    a=C[t-5]; s=np.sign(a); x=s*(C[385]-O[t]); c=(x>0); v=s!=0
    z=a.abs()/a.abs().shift().rolling(20).mean()
    st=pd.concat([C[0]]+[C[m].sub(C[m-5]) for m in range(5,t,5)],axis=1); eff=a.abs()/st.abs().sum(axis=1)
    hi,lo=H.loc[:,:t-5].max(axis=1),Lo.loc[:,:t-5].min(axis=1); pos=((a-lo)/(hi-lo)); pos=pos.where(s>0,1-pos)
    rng=(hi-lo)/(hi-lo).shift().rolling(20).mean()
    g=np.sign(D['gap'])*s; gz=D['gap'].abs()/D['gap'].abs().shift().rolling(20).mean(); V=D['V'][t-5]
    sn=np.sign(a).astype(float); up=s>0
    conds={'all':v,'up morning':up,'down morning':s<0,'big move':z>=1.5,'with gap':g>0,'against gap':g<0,'with big gap':(g>0)&(gz>=1.5),'against big gap':(g<0)&(gz>=1.5),
      'with 200d trend':(up&(trend==1))|(~up&v&(trend==0)),'against 200d trend':(~up&v&(trend==1))|(up&(trend==0)),
      'high vol (top third)':rvr>=.67,'low vol (bottom third)':rvr<.33,'high volume >=1.3x':V>=1.3,'low volume <0.8x':V<.8,
      'clean path':eff>=eff.shift().rolling(250,min_periods=60).quantile(.67),'choppy path':eff<eff.shift().rolling(250,min_periods=60).quantile(.33),
      'near extreme':pos>=.9,'faded from extreme':pos<.6,'wide range':rng>=1.3,'narrow range':rng<.7,'with prior day':np.sign(prev)*s>0,'against prior day':np.sign(prev)*s<0}
    for i,w in enumerate(['Mon','Tue','Wed','Thu','Fri']): conds[w]=pd.Series(idx.dayofweek==i,index=idx)
    for n1,n2 in [('big move','high volume >=1.3x'),('big move','clean path'),('big move','near extreme'),('big move','high vol (top third)'),('big move','with gap'),('big move','against gap'),('big move','with 200d trend'),('big move','against 200d trend')]: conds[n1+' + '+n2]=conds[n1]&conds[n2]
    # drift-matched base: expected win rate given up/down mix
    base_up=(C[385]-O[t]>0).mean()
    for n,k in conds.items():
        k=(k&v).fillna(False).astype(bool); d1,d2=summ(k&disc,x,c),summ(k&~disc,x,c); al=summ(k,x,c)
        fu=(up&k).sum()/max(k.sum(),1); rows.append((t,n,*al,100*(fu*base_up+(1-fu)*(1-base_up)),*d1,*d2))
    F[t]=dict(a=a,z=z,eff=eff,pos=pos,rng=rng,gap=D['gap'],V=V,trend=trend.astype(float),rvr=rvr,prev=prev,y=C[385]-O[t])
R=pd.DataFrame(rows,columns='t cond n win bps tstat base n1 win1 bps1 t1 n2 win2 bps2 t2'.split()); R.to_csv(sys.argv[3]+'/conditions.csv',index=False)
pd.set_option('display.width',220); print(R.round(1).to_string()); 
print('corr disc vs holdout bps',R[(R.n1>=60)&(R.n2>=60)][['bps1','bps2']].corr().iloc[0,1])
top=R[(R.n1>=60)].nlargest(12,'t1'); print('TOP BY DISCOVERY\n',top.round(1).to_string())
# extremes set, re-cross of open
print('EXTREMES: t, P(day high or low... in)'); ho=H.max(axis=1); l=Lo.min(axis=1)
for t in (5,15,30,60,90,120,180,240,330):
    hh=H.loc[:,:t-5].max(axis=1)>=ho-1e-12; ll=Lo.loc[:,:t-5].min(axis=1)<=l+1e-12; a=C[t-5]; s=np.sign(a); big=a.abs()/a.abs().shift().rolling(20).mean()>=1.5
    opp=pd.Series(np.where(s>0,ll,hh),index=idx)
    touch=pd.Series(np.where(s>0,Lo.loc[:,t:].min(axis=1)<=0,H.loc[:,t:].max(axis=1)>=0),index=idx)
    print(t,'high in %.0f low in %.0f either %.0f both %.0f | opposite extreme in: all %.0f big %.0f | returns to open: all %.0f big %.0f'%tuple(100*q for q in (hh.mean(),ll.mean(),(hh|ll).mean(),(hh&ll).mean(),opp[s!=0].mean(),opp[big].mean(),touch[s!=0].mean(),touch[big].mean())))
# strategies w/ stops; stop checked on 5-min bars, fill at stop or bar open if gapped through
def sim(t,k,stop,cost=2e-4):
    a=C[t-5]; s=np.sign(a); hi,lo=H.loc[:,:t-5].max(axis=1),Lo.loc[:,:t-5].min(axis=1); out={}
    for d in idx[k]:
        q=s[d]; e=O.at[d,t]; r=None
        if stop=='open': S=0.
        elif stop=='mid': S=(hi[d]+lo[d])/2
        elif stop=='range': S=lo[d] if q>0 else hi[d]
        else: S=None
        if S is not None and q*(e-S)>0:
            hit=(Lo.loc[d,t:]<=S) if q>0 else (H.loc[d,t:]>=S)
            if hit.any(): m=hit.idxmax(); o=O.at[d,m]; r=q*((min(o,S) if q>0 else max(o,S))-e)
        if r is None: r=q*(C.at[d,385]-e)
        out[d]=r-cost
    return pd.Series(out)
print('STRATEGY net 2bps round trip')
for t in (15,30,60,120):
    s=np.sign(C[t-5]); big=(F[t]['z']>=1.5)&(s!=0)
    for kn,k in (('all',s!=0),('big',big)):
        for stop in (None,'open','mid','range'):
            r=sim(t,k,stop); f=r.reindex(idx).fillna(0); eq=f.cumsum(); dd=(eq-eq.cummax()).min()
            p=lambda z:(z.mean()*1e4,z.mean()/z.std()*len(z)**.5)
            print(t,kn,stop,'n %d win %.0f bps %.1f t %.2f sharpe %.2f maxdd %.1f%%'%(len(r),(r>0).mean()*100,*p(r),f.mean()/f.std()*252**.5,dd*100),'| 16-20 %.1f (%.1f) 21+ %.1f (%.1f)'%(*p(r[r.index<'2021']),*p(r[r.index>='2021'])))
bh=rc; print('buy hold sharpe %.2f'%(bh.mean()/bh.std()*252**.5))
# walk-forward ridge logistic
from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline; from sklearn.ensemble import HistGradientBoostingClassifier; from sklearn.metrics import roc_auc_score
print('MODEL walk-forward by year')
for t in (30,60,120):
    f=F[t]; X=pd.DataFrame({k:v for k,v in f.items() if k!='y'}); X['s']=np.sign(X.a); 
    for k in ('z','eff','pos','rng','V'): X['s_'+k]=X[k]*X.s
    y=(f['y']>0); g=X.notna().all(axis=1); X,yy=X[g],y[g]
    for nm,mk in (('logit',lambda:make_pipeline(StandardScaler(),LogisticRegression(C=.05,max_iter=1000))),('gbm',lambda:HistGradientBoostingClassifier(max_depth=3,learning_rate=.03,max_iter=80,min_samples_leaf=60,random_state=0))):
        P=[]
        for yr in range(2019,2027):
            tr,te=X.index.year<yr,X.index.year==yr; P.append(pd.Series(mk().fit(X[tr],yy[tr]).predict_proba(X[te])[:,1],index=X.index[te]))
        P=pd.concat(P); Y=yy[P.index]; r=f['y'][P.index]; conf=(P-.5).abs()>=(P-.5).abs().quantile(.75)
        print(t,nm,'n',len(P),'AUC %.3f acc %.1f always-up %.1f | top-quarter confidence acc %.1f, up share %.0f, up days there %.1f'%(roc_auc_score(Y,P),((P>.5)==Y).mean()*100,Y.mean()*100,((P>.5)==Y)[conf].mean()*100,(P>.5)[conf].mean()*100,Y[conf].mean()*100))
