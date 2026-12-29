"""Morning-direction strategy search on QQQ. Usage: python strat.py QQQ_5min.csv TQQQ_5min.csv TQQQ_5min_new.csv out_dir
Variants are ranked on 2016-2020 and judged on 2021 on. All signals use data known at the entry bar's open."""
import sys, itertools, numpy as np, pandas as pd
def raw(p):
    d=pd.read_csv(p,parse_dates=['timestamp']); d['date']=d.timestamp.dt.normalize(); d['m']=d.timestamp.dt.hour*60+d.timestamp.dt.minute-570
    d=d[(d.m>=0)&(d.m<390)].drop_duplicates('timestamp')
    return {c:d.pivot(index='date',columns='m',values=c).reindex(columns=range(0,390,5)) for c in ['Open','High','Low','Close','Volume']}
def rel(P,lev,pc0=np.nan):
    """prices as growth from the prior close, de-levered: TQQQ resets daily, so (P/prior close-1)/3 is the QQQ move"""
    C=P['Close'].ffill(axis=1); dc=C[385]; pc=dc.shift(); pc.iloc[0]=pc0
    f=lambda x:1+(x.div(pc,axis=0)-1)/lev
    n=P['Close'].notna().sum(axis=1); ok=(n>=76)&P['Close'][385].notna()&P['Open'][0].notna()&pc.notna()
    return f(P['Open'].fillna(C)),f(P['High'].fillna(C)),f(P['Low'].fillna(C)),f(C),P['Volume'].fillna(0),ok
q,t0,t1=map(raw,sys.argv[1:4]); Q=rel(q,1); N=rel(t1,3,t0['Close'].ffill(axis=1)[385].iloc[-1])
drag=float(sys.argv[5])/252 if len(sys.argv)>5 else 0.
O,H,L,C,V,ok=[pd.concat([a,b]) for a,b in zip(Q,N)]
idx=O.index; ok=ok.values; day=(C[385].fillna(1)-1).values.copy(); day[idx>='2023-02-21']+=drag
O,H,L,C,V=[x.values for x in (O,H,L,C,V)]
D=len(idx); tr=idx<'2021'; ho=~tr; Cc=1e-4  # cost per side
S=lambda r,k=slice(None):r[k].mean()/r[k].std()*252**.5 if r[k].std()>0 else 0
CG=lambda r,k=slice(None):np.prod(1+r[k])**(252/len(r[k]))-1
def DD(r): e=np.cumprod(1+r); return (e/np.maximum.accumulate(e)-1).min()
rs=pd.Series(day,idx); px=(1+rs).cumprod(); tr200=(px.shift()>px.shift().rolling(200).mean()).values; has200=px.shift().rolling(200).mean().notna().values
prev=np.sign(rs.shift().fillna(0)).values; vol20=(rs.shift().rolling(20).std()*252**.5).values
o=O[:,0]; gap=np.sign(o-1)
X={}; pos={}  # name -> net daily return
# A: enter at a fixed time in the direction so far
for t in (15,30,45,60,90,120):
    i=t//5; mv=C[:,i-1]/o-1; s=np.sign(mv); am=pd.Series(np.where(ok,abs(mv),np.nan)); z=(am/am.shift().rolling(20,min_periods=15).mean()).values
    hi,lo=H[:,:i].max(1),L[:,:i].min(1); e=O[:,i]
    for st in ('none','open','mid'):
        lvl={'none':np.where(s>0,0,9.),'open':o,'mid':(hi+lo)/2}[st]; lvl=np.where(s*(e-lvl)>0,lvl,np.where(s>0,0,9.))
        hit=np.where(s[:,None]>0,L[:,i:]<=lvl[:,None],H[:,i:]>=lvl[:,None]); any_=hit.any(1); j=hit.argmax(1)+i
        ob=O[np.arange(D),j]; fill=np.where(s>0,np.minimum(ob,lvl),np.maximum(ob,lvl)); x=np.where(any_,fill,C[:,77])
        g=s*(x/e-1)-2*Cc
        for zq,side,fl in itertools.product((0,1,1.5),('both','long','short'),('any','against prior day','with gap','with trend')):
            k=ok&(s!=0)&(np.nan_to_num(z)>=zq)&{'both':True,'long':s>0,'short':s<0}[side]
            k=k&{'any':True,'against prior day':s*prev<0,'with gap':s*gap>0,'with trend':has200&(s==np.where(tr200,1,-1))}[fl]
            n=f'A t{t} z{zq} {side} | {fl} | stop {st}'; X[n]=np.where(k,g,0); pos[n]=k*s
# B: breakout from the usual range (noise band), checked each half hour, trailing exit
tp=(H+L+C)/3; vwap=np.cumsum(tp*V,1)/np.maximum(np.cumsum(V,1),1)
mvall=pd.DataFrame(np.where(ok[:,None],abs(C/o[:,None]-1),np.nan)); sig=mvall.shift().rolling(14,min_periods=10).mean().values
base_u,base_l=np.maximum(o,1),np.minimum(o,1)
for mult,start,last,side,ex in itertools.product((.75,1,1.25,1.5),(30,60),(120,360),('both','long'),('band','vwap')):
    p=np.zeros(D); r=np.ones(D); turn=np.zeros(D); valid=ok&~np.isnan(sig[:,5])
    prevpx=O[:,start//5].copy()
    for t in range(start,390,30):
        i=t//5; e=O[:,i]; r*=1+p*(e/prevpx-1); prevpx=e
        c=C[:,i-1]; u=base_u*(1+mult*sig[:,i-1]); l=base_l*(1-mult*sig[:,i-1])
        su=np.maximum(u,vwap[:,i-1]) if ex=='vwap' else u; sl=np.minimum(l,vwap[:,i-1]) if ex=='vwap' else l
        new=np.where((p>0)&(c<su),0,np.where((p<0)&(c>sl),0,p))
        if t<=last: new=np.where(c>u,np.where((ex=='vwap')&(c<su),new,1),np.where((c<l)&(side=='both'),np.where((ex=='vwap')&(c>sl),new,-1),new))
        new=np.where(valid,new,0); turn+=abs(new-p); p=new
    r*=1+p*(C[:,77]/prevpx-1); turn+=abs(p); n=f'B band {mult} from {start} last entry {last} {side} | exit {ex}'; X[n]=r-1-turn*Cc
# C: hold QQQ, but step aside (or add) after the morning
for t in (15,30,60,90,120):
    i=t//5; mv=C[:,i-1]/o-1; s=np.sign(mv); am=pd.Series(np.where(ok,abs(mv),np.nan)); z=np.nan_to_num((am/am.shift().rolling(20,min_periods=15).mean()).values); rest=C[:,77]/O[:,i]-1
    for zq,fl,act in itertools.product((0,1,1.5),('any','below 200d','above 200d'),('exit on down','add on up','both','exit on up')):
        f=ok&(z>=zq)&{'any':True,'below 200d':has200&~tr200,'above 200d':has200&tr200}[fl]
        w=np.where(f&(s<0)&(act in('exit on down','both')),-1,np.where(f&(s>0)&(act in('add on up','both')),1,np.where(f&(s>0)&(act=='exit on up'),-1,0)))
        n=f'C hold QQQ, t{t} z{zq} {act} | {fl}'; X[n]=day+w*rest-abs(w)*2*Cc
X={n:np.nan_to_num(r) for n,r in X.items()}
day=np.nan_to_num(day)
R=pd.DataFrame([dict(name=n,fam=n[0],n_tr=int((r[tr]!=0).sum()),sh_tr=S(r,tr),cagr_tr=CG(r,tr)*100,sh_ho=S(r,ho),cagr_ho=CG(r,ho)*100,dd_ho=DD(r[ho])*100,sh_all=S(r),cagr_all=CG(r)*100) for n,r in X.items()])
if __name__=='__main__':
    pd.set_option('display.width',230,'display.max_colwidth',90); R.to_csv(sys.argv[4]+'/strategies.csv',index=False)
    print('years',idx[0],idx[-1],D,'BH train S %.2f CAGR %.1f | hold S %.2f CAGR %.1f DD %.1f | all %.2f %.1f'%(S(day,tr),CG(day,tr)*100,S(day,ho),CG(day,ho)*100,DD(day[ho])*100,S(day),CG(day)*100),'2023+ total %.0f%%'%((np.prod(1+day[idx>='2023-02-21'])-1)*100))
    for f,g in R.groupby('fam'):
        print('\nFAMILY',f,len(g),'corr train/hold Sharpe %.2f'%g.sh_tr.corr(g.sh_ho),'median hold Sharpe %.2f'%g.sh_ho.median(),'| best by TRAIN:'); print(g[g.n_tr>=100].nlargest(8,'sh_tr').round(2).to_string(index=False))
        print(' best by HOLDOUT (hindsight, for scale):'); print(g.nlargest(3,'sh_ho').round(2).to_string(index=False))
