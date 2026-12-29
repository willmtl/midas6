import pandas as pd,numpy as np,sys
from concurrent.futures import ProcessPoolExecutor
T=pd.read_pickle('M2.pkl');cal=pd.read_pickle('QQQ.pkl').index;pos={d:i for i,d in enumerate(cal)};N=len(cal)
P=np.stack(T.path);E=(T.sig<'2021')&(T.g=='top');E=(T.din<'2021')&(T.g=='top')
cut={s:T[s][E].median() for s in('qdd','vxn','volj','sigday')}
T['n']=(T.qdd<=cut['qdd']).astype(int)+(T.vxn>=cut['vxn'])+(T.volj>=cut['volj'])+(T.sigday>=cut['sigday'])
T['weak']=(T.rs12<.5)&(T.vr<1.3)          # the other study's skip rule
hit=P[:,:,1]>=1.2;an=hit.any(1);dd=np.where(an,hit.argmax(1),20);T['hold']=dd+1
R=[]   # daily growth of 1 unit put in at the entry open, net 10 bp
for p,a,d in zip(P,an,dd):
    x=p[:d+1,3].copy()
    if a: x[-1]=max(p[d,0],1.2)
    x[-1]-=.001;R.append(np.diff(np.r_[1,x]))
T['r']=[x.sum()*100 for x in R];T['j']=[pos[d] for d in T.din]
W={'logged':pd.read_csv('m6/backend/_wheel_equity.csv',index_col=0,parse_dates=True).wheel.reindex(cal).ffill().where(cal<='2026-12-18').pct_change(fill_method=None).values,'simple':pd.read_pickle('SW.pkl').reindex(cal).pct_change(fill_method=None).values}
SPAN={'logged':('2020-03-03','2026-12-18'),'simple':('2011-04-04','2025-12-12')}
n=T.n.values;wk=T.weak.values
POL={'every trade, 6%':np.full(len(T),.06),'skip 0 signs':np.where(n==0,0,.06),'size by signs 0/3/6%':np.select([n==0,n<=2],[0,.03],.06),'only 3-4 signs':np.where(n>=3,.06,0),
     'skip weak+low volume':np.where(wk,0,.06),'skip either':np.where(wk|(n==0),0,.06),'skip only if both':np.where(wk&(n==0),0,.06)}
def run(z,wh,g,drop=None,seed=0,bysign=False,slots=5):
    """account in the wheel; each open trade takes z of equity out of it until its exit. at most `slots` trades. ties on a day: random, or most signs first"""
    rng=np.random.default_rng(seed);k=np.flatnonzero((T.g.values==g)&(z>0)&(~drop if drop is not None else True));a,b=(cal.searchsorted(pd.Timestamp(x)) for x in SPAN[wh])
    k=k[(T.j.values[k]>=a)&(T.j.values[k]+20<=b)];key=rng.random(len(k));o=np.lexsort((key,-n[k] if bysign else np.zeros(len(k)),T.j.values[k]))
    ret=np.zeros(N);use=np.zeros(N);busy=[];c=0;own=0
    for i in k[o]:
        j=T.j.values[i];busy=[x for x in busy if x>j]
        if len(busy)>=slots: continue
        h=T.hold.values[i];busy.append(j+h);ret[j:j+h]+=z[i]*R[i];use[j:j+h]+=z[i];c+=1
    w=np.nan_to_num(W[wh]);x=(1-use)*w+ret;return x[a:b+1],use[a:b+1],c,cal[a:b+1]
def st(x,d,lo=None,hi=None):
    m=np.ones(len(x),bool)
    if lo: m&=(d>=lo)&(d<=hi)
    x=x[m];q=np.cumprod(1+x);return (q[-1]**(252/len(x))-1)*100,x.mean()/x.std()*252**.5,(q/np.maximum.accumulate(np.maximum(q,1))-1).min()*100
def many(args):
    z,wh,g,drop,bys,sp=args;o=[]
    for s in range(40): x,u,c,d=run(z,wh,g,drop,s,bys);o.append([*st(x,d,*sp),u.mean()*100,c])
    return np.mean(o,0)
if __name__=='__main__':
    print('cuts',cut);a25=(T.din.dt.to_period('M')=='2025-04').values;y20=(T.din.dt.year==2020).values
    jobs=[];lab=[]
    for wh,sps in(('logged',[('2020-03','2026-12'),('2021-01-01','2026-12-18')]),('simple',[('2011-04-04','2020-12-31'),('2021-01-01','2025-12-12')])):
        for sp in sps:
            for g in('top','next'):
                for dn,dr in(('all',None),('no Apr 2025',a25),('no 2020',y20),('neither',a25|y20)):
                    if dn!='all' and g=='next' and dn!='neither': continue
                    for p,z in {'wheel alone':np.zeros(len(T)),**POL}.items(): jobs.append((z,wh,g,dr,False,sp));lab.append((wh,sp[0][:7]+'..'+sp[1][:4],g,dn,p))
    with ProcessPoolExecutor(4) as ex: r=list(ex.map(many,jobs,chunksize=4))
    D=pd.DataFrame(lab,columns='wheel span list drop policy'.split()).join(pd.DataFrame(r,columns='CAGR Sharpe DD use trades'.split()));D.to_csv('acct_results.csv',index=False)
    pd.set_option('display.width',250)
    for k,q in D.groupby(['wheel','span','list','drop'],sort=False): print('\n##',k);print(q[['policy','CAGR','Sharpe','DD','use','trades']].round(2).to_string(index=False))
    print('\n## ties: most signs first, instead of random')
    for wh,sp in(('logged',('2021-01-01','2026-12-18')),('simple',('2011-04-04','2020-12-31'))):
        for p in('every trade, 6%','skip 0 signs','size by signs 0/3/6%'): print(wh,sp[0][:4],p,many((POL[p],wh,'top',None,True,sp)).round(2))
    print('\n## overlap of the two filters, average result per trade');T['era']=np.where(T.din<'2021','<=2020','2021+');T['sg']=pd.cut(T.n,[-1,0,2,4],labels=['0','1-2','3-4'])
    print(T.groupby(['g','era','sg','weak'],observed=True).r.agg(['size','mean','median']).round(1).unstack('weak').to_string())
    for g in('top','next'):
        q=T[T.g==g];print(g,'0 signs:',(q.n==0).sum(),'weak:',q.weak.sum(),'both:',((q.n==0)&q.weak).sum(),'expected if unrelated: %.0f'%((q.n==0).mean()*q.weak.mean()*len(q)))
    print('\n## luck: shuffle the sign counts among trades, 300 times; gain in Sharpe over taking every trade')
    for wh,sp,g in(('logged',('2021-01-01','2026-12-18'),'top'),('simple',('2011-04-04','2020-12-31'),'top'),('logged',('2021-01-01','2026-12-18'),'next')):
        f=lambda z:np.mean([st(*(lambda q:(q[0],q[3]))(run(z,wh,g,None,s)),*sp)[:2] for s in range(12)],0);b=f(POL['every trade, 6%'])
        for p in('skip 0 signs','size by signs 0/3/6%'):
            ob=f(POL[p])-b;rng=np.random.default_rng(1);z0=POL[p].copy();ix=np.flatnonzero((T.g==g)&(T.din>=sp[0])&(T.din<=sp[1]));e=[]
            for _ in range(300):
                z=z0.copy();z[ix]=z0[rng.permutation(ix)];x,u,c,d=run(z,wh,g,None,int(rng.integers(1e6)));e.append(np.array(st(x,d,*sp)[:2])-b)
            e=np.array(e);print(wh,sp[0][:4],g,p,'CAGR gain %+.2f (chance %.0f%%), Sharpe gain %+.3f (chance %.0f%%)'%(ob[0],100*(e[:,0]>=ob[0]).mean(),ob[1],100*(e[:,1]>=ob[1]).mean()))
