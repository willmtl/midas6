"""Usage: python odds.py QQQ_5min.csv TQQQ_5min.csv TQQQ_5min_new.csv out_dir"""
import sys, numpy as np, pandas as pd
T=[5,15,30,60,90,120,180,240,330]
def load(p,lev):
    d=pd.read_csv(p,parse_dates=['timestamp']); d['day']=d.timestamp.dt.normalize()
    d['m']=(d.timestamp.dt.hour*60+d.timestamp.dt.minute)-570
    d=d[(d.m>=0)&(d.m<390)].drop_duplicates('timestamp')
    C=d.pivot(index='day',columns='m',values='Close'); O=d.pivot(index='day',columns='m',values='Open')
    n0=len(C); full=C.notna().sum(axis=1)>=76
    ok=full&C[385].notna()&O[0].notna(); print(p.split('/')[-1],'days',n0,'kept',ok.sum(),'dropped',list(C.index[~ok].strftime('%y-%m-%d')))
    C=C.ffill(axis=1); r=pd.DataFrame(index=C.index)
    r['open']=O[0]; r['close']=C[385]; r['pc']=r.close.shift()
    r['gap']=np.log(r.open/r.pc)/lev
    r['day']=np.log(r.close/r.open)/lev
    for t in T:
        r[f'a{t}']=np.log(C[t-5]/r.open)/lev
        ent=O[t].fillna(C[t-5]); r[f'b{t}']=np.log(r.close/ent)/lev
    return r[ok]
q,tq,new=load(sys.argv[1],1),load(sys.argv[2],3),load(sys.argv[3],3)
# proxy check on overlap
j=q.join(tq,rsuffix='_t',how='inner')
print('PROXY overlap',len(j)); 
for t in T: print(t,'sign agree a %.4f b %.4f corr b %.4f'%((np.sign(j[f'a{t}'])==np.sign(j[f'a{t}_t'])).mean(),(np.sign(j[f'b{t}'])==np.sign(j[f'b{t}_t'])).mean(),j[f'b{t}'].corr(j[f'b{t}_t'])))
al=pd.concat([q.assign(per='2016-23'),new.assign(per='2023-26')]).sort_index()
print('max |gap|',al.gap.abs().nlargest(4).to_dict()); print('days',len(al),al.index[0],al.index[-1],al.per.value_counts().to_dict())
rng=np.random.default_rng(0)
def wil(k,n,z=1.96):
    p=k/n; c=(p+z*z/2/n)/(1+z*z/n); h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return c-h,c+h
rows=[]
def stat(d,t,lab):
    a,b=d[f'a{t}'].values,d[f'b{t}'].values; s=np.sign(a); k=s!=0; a,b,s=a[k],b[k],s[k]; dy=d['day'].values[k]
    n=len(a)
    if n<40: return
    hold=(np.sign(dy)==s); cont=np.sign(b)==s; nz=b!=0
    # null: remainder shuffled over days
    nh=[];nc=[]
    for _ in range(300):
        pb=rng.permutation(b); nh.append((np.sign(a+pb)==s).mean()); nc.append((np.sign(pb)==s).mean())
    x=s*b*1e4; lo,hi=wil(cont.sum(),n)
    rows.append(dict(set=lab,t=t,n=n,hold=hold.mean()*100,hold_null=np.mean(nh)*100,cont=cont.mean()*100,cont_lo=lo*100,cont_hi=hi*100,cont_null=np.mean(nc)*100,p_shuf=(1+sum(z>=cont.mean() for z in nc))/301,bps=x.mean(),tstat=x.mean()/x.std(ddof=1)*np.sqrt(n)))
for lab,d in [('all',al)]+list(al.groupby('per')):
    for t in T: stat(d,t,lab)
for t in T:
    stat(al[al[f'a{t}']>0],t,'up'); stat(al[al[f'a{t}']<0],t,'down')
    g=np.sign(al.gap)==np.sign(al[f'a{t}']); stat(al[g],t,'gap agrees'); stat(al[~g],t,'gap opposes')
    m=al[f'a{t}'].abs(); z=m/m.shift().rolling(20).mean()   # prior 20 days, same clock time
    for lab,k in [('small <0.5x',z<.5),('normal 0.5-1.5x',(z>=.5)&(z<1.5)),('big >=1.5x',z>=1.5)]:
        stat(al[k],t,lab)
        for p in ['2016-23','2023-26']: stat(al[k&(al.per==p)],t,lab+' '+p)
        if 'big' in lab:
            stat(al[k&(al[f'a{t}']>0)],t,'big up'); stat(al[k&(al[f'a{t}']<0)],t,'big down')
    for lo,hi in [(0,.25),(.25,.5),(.5,1),(1,99)]:
        stat(al[(m*100>=lo)&(m*100<hi)],t,f'move {lo}-{hi}%')
R=pd.DataFrame(rows); R.to_csv(sys.argv[4]+'/odds.csv',index=False); al.to_csv(sys.argv[4]+'/days.csv')
pd.set_option('display.width',220); print(R.round(2).to_string())
print('base: P(day up) %.3f'%(al.day>0).mean(), {t:round((al[f'b{t}']>0).mean(),3) for t in T})
print('by year, cont / hold')
for t in (30,60,120): print(t,{y:(round((np.sign(d[f'b{t}'])==np.sign(d[f'a{t}'])).mean()*100),round((np.sign(d.day)==np.sign(d[f'a{t}'])).mean()*100),len(d)) for y,d in al.groupby(al.index.year)})
