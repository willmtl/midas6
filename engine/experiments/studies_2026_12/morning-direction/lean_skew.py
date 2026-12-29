"""Noise band (hourly checks, 14-day band, exit through max(band, VWAP)) with a long/short lean, held as TQQQ (long) or SQQQ (short, modelled as -3x QQQ).
Usage: python skew.py QQQ.csv TQQQ.csv TQQQ_new.csv out 0.039 strat.py midas_dir"""
import sys; src=open(sys.argv[6]).read().split('X={}; pos={}')[0]; exec(src); MD=sys.argv[7]
day=np.nan_to_num(day); c14=pd.Series(day,idx).shift().rolling(14).std().values; mult=np.minimum(4,.02/c14); mult=np.where(np.isnan(mult),1,mult)
tp=(H+L+C)/3; vw=np.cumsum(tp*V,1)/np.maximum(np.cumsum(V,1),1)
sg=pd.DataFrame(np.where(ok[:,None],abs(C/o[:,None]-1),np.nan)).rolling(14,min_periods=10).mean().shift().values
U=np.maximum(o,1)[:,None]*(1+sg); B=np.minimum(o,1)[:,None]*(1-sg); good=ok&~np.isnan(sg[:,5])
def band(cost):
    out=[]
    for d in (1,-1):   # sides are independent: one can only open after the other has closed
        P=lambda x:1+3*d*(x-1); p=np.zeros(D,bool); px=np.ones(D); r=np.zeros(D); n=np.zeros(D)
        for t in range(30,331,60):
            i=t//5; c=C[:,i-1]; f=P(O[:,i]); lv=np.maximum(U[:,i-1],vw[:,i-1]) if d>0 else np.minimum(B[:,i-1],vw[:,i-1])
            ex=p&(c<lv if d>0 else c>lv); r[ex]+=(f/px-1)[ex]-3*cost; p&=~ex
            en=good&~p&(c>U[:,i-1] if d>0 else c<B[:,i-1]); px=np.where(en,f,px); r[en]-=3*cost; n[en]+=1; p|=en
        r+=np.where(p,P(C[:,77])/px-1-3*cost,0); out.append((np.nan_to_num(r),n))
    return out
e=pd.read_csv(MD+'/backend/_stack_equity.csv',index_col=0,parse_dates=True); stk=e['A+3D take 4x, wait'].pct_change()
nb=pd.read_pickle(MD+'/engine/reports/noise_band_QQQ.pkl'); nb.index=pd.to_datetime(nb.index).normalize()
t50=(px.shift()>px.shift().rolling(50).mean()).values; dn=lambda k:np.where(k,1,0)
LE={'both sides equal':(1,1),'long only':(1,0),'short only':(0,1),'long full, short half':(1,.5),'long half, short full':(.5,1),'200d trend: with it only':(dn(tr200),dn(~tr200)),'200d trend: other side half':(np.where(tr200,1,.5),np.where(tr200,.5,1)),'50d trend: with it only':(dn(t50),dn(~t50)),'50d trend: other side half':(np.where(t50,1,.5),np.where(t50,.5,1))}
v=slice(220,None); I=idx[v]; f=lambda r:'%5.1f %5.2f %6.1f'%(CG(r)*100,S(r),DD(r)*100)
for cost in (.5e-4,1e-4):
    (l,nl),(s,ns)=band(cost)
    if cost==.5e-4:
        chk=pd.concat([pd.Series((l+s)/3,idx),nb['r']],axis=1).dropna(); print('corr with repo noise band',chk.corr().iloc[0,1].round(3)); print('trades/yr long %.0f short %.0f'%(nl[v].sum()/len(I)*252,ns[v].sum()/len(I)*252))
        for nm,x in (('long',l),('short',s)): z=x[v][x[v]!=0]/3*1e4; q=np.sort(z); print(nm,'days',len(z),'win %.0f mean %.1f med %.1f sum %.1f%% w/o best5%% %.1f%%'%((z>0).mean()*100,z.mean(),np.median(z),z.sum()/100,q[:-int(.05*len(q))].sum()/100),'by regime mean: above200 %.1f below %.1f'%(np.nanmean((x[v]/3*1e4)[(x[v]!=0)&tr200[v]]),np.nanmean((x[v]/3*1e4)[(x[v]!=0)&~tr200[v]])))
    print('\ncost %.1fbp QQQ-equiv/side; account weight .3 x vol size, cash capped 20%% of account | CAGR Sharpe DD: all | 2016-20 | 2021+ | worst day, worst month, max cash'%(cost*1e4))
    k=np.minimum(.3*mult/3,.2)
    for n,(a,b) in LE.items():
        r=(k*(a*l+b*s))[v]; a_=I<'2021'; mo=pd.Series(r,I).resample('ME').apply(lambda x:(1+x).prod()-1).min(); print(f'{n:28}',f(r),'|',f(r[a_]),'|',f(r[~a_]),'| %.2f %.1f'%(r.min()*100,mo*100),'losing-day avg %.2f'%(r[r<0].mean()*100))
    J=pd.DataFrame({n:k*(a*l+b*s) for n,(a,b) in LE.items()},idx).join(stk.rename('stack'),how='inner').dropna(); T=J['stack'].values; h=J.index<'2023'
    print('STACK',f(T),'|',f(T[h]),'|',f(T[~h]),'worst day %.2f'%(T.min()*100)); bad=np.argsort(T)[:17]; print('avg cash used on trade days %.1f%%'%(k[(l!=0)|(s!=0)].mean()*100))
    for n in LE:
        x=J[n].values; r=T+x; z=.8*T+x; print(f'{n:28} free cash',f(r),'|',f(r[h]),'|',f(r[~h]),'worst %.2f'%(r.min()*100),' || carve 20%',f(z),'|',f(z[~h]),'| on stack worst17 %.2f corr %.2f'%(x[bad].mean()*100,np.corrcoef(x,T)[0,1]))
