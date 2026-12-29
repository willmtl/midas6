"""Does the morning signal help the Midas6 strategies? Usage: python fit.py QQQ.csv TQQQ.csv TQQQ_new.csv out 0.039 strat.py midas_dir"""
import sys; src=open(sys.argv[6]).read().split("if __name__=='__main__'")[0]; MD=sys.argv[7]
st=pd=None
for cc in ('1e-4','2e-4'):
    exec(src.replace('Cc=1e-4','Cc='+cc))
    if cc=='1e-4': pk=[n for f in 'AB' for n in R[(R.fam==f)&(R.n_tr>=100)].nlargest(10,'sh_tr').name]
    b=pd.Series(np.mean([X[n] for n in pk],0),idx); q=pd.Series(day,idx)
    e=pd.read_csv(MD+'/backend/_stack_equity.csv',index_col=0,parse_dates=True); s=e['A+3D take 4x, wait'].pct_change(); w=e['wheel alone'].pct_change()
    J=pd.concat(dict(stack=s,wheel=w,bk=b,q=q),axis=1).dropna()
    if cc=='1e-4': print(J.index[0].date(),J.index[-1].date(),len(J)); print(J.corr().round(2).to_string())
    m=lambda r:'%5.1f %5.2f %6.1f'%(CG(r.values)*100,S(r.values),DD(r.values)*100)
    print('cost/side',cc,' all | 2020-22 | 2023+')
    for base in ('stack','wheel'):
        for n,r in ((base,J[base]),('+0.5x basket on top',J[base]+.5*J.bk),('+1x basket on top',J[base]+J.bk),('+2x basket on top',J[base]+2*J.bk),('80% + 20% basket',.8*J[base]+.2*J.bk),('basket alone',J.bk)): print(f'{n:22}',m(r),'|',m(r[:'2022']),'|',m(r['2023':]))
    if cc=='1e-4':
        for k in (17,85): bad=J.nsmallest(k,'stack'); print('stack worst',k,'days: stack %.2f%% QQQ %.2f%% basket %.2f%% (up %.0f%%)'%(bad['stack'].mean()*100,bad.q.mean()*100,bad.bk.mean()*100,(bad.bk>0).mean()*100))
        for y,g in J.groupby(J.index.year): print(y,'stack %.1f basket %.1f'%(100*((1+g['stack']).prod()-1),100*((1+g.bk).prod()-1)),end='; ')
        rg=np.random.default_rng(1); N=len(J); ix=(rg.integers(0,N,(4000,N//20+1))[:,:,None]+np.arange(20)).reshape(4000,-1)[:,:N]%N
        a0=J['stack'].values; a1=a0+J.bk.values; f=lambda a:a[ix].mean(1)/a[ix].std(1)*252**.5; d=f(a1)-f(a0); print('\nSharpe gain +1x CI',np.percentile(d,[2.5,50,97.5]).round(2))
# buyback day trade filtered by QQQ's morning
B=pd.read_csv(MD+'/engine/reports/buyback_authsize_intraday_rows.csv'); B['filed']=pd.to_datetime(B.filed)
G=pd.DataFrame({'m5':C[:,0]/o-1,'m15':C[:,2]/o-1,'m30':C[:,5]/o-1,'gapq':o-1,'ok':ok},index=idx)
B=B.join(G,on='filed'); print('\nbuyback rows',len(B),'matched',B.m15.notna().sum(),B.filed.min().date(),B.filed.max().date()); B=B[B.ok==True]
def t(x): x=x.dropna()*100; return 'n %3d win %4.0f%% mean %5.2f%% med %5.2f%% t %5.2f'%(len(x),(x>0).mean()*100,x.mean(),x.median(),x.mean()/x.std()*len(x)**.5)
for sig,col in (('gapq','09:30-15:55'),('m15','09:45-15:55'),('m30','10:00-15:55')):
    print(sig,col,'all',t(B[col]))
    for n,k in (('QQQ up',B[sig]>0),('QQQ down',B[sig]<0)):
        for p,h in (('all',B.filed>'1900'),('to 2020',B.filed<'2021'),('2021+',B.filed>='2021')): print('  ',n,p,t(B[col][k&h]))
nb=pd.read_pickle(MD+'/engine/reports/noise_band_QQQ.pkl')['r']; nb.index=pd.to_datetime(nb.index).normalize(); stk,qq=J['stack'].copy(),J['q'].copy()
for cc in ('0.3e-4','1e-4'):
    exec(src.replace('Cc=1e-4','Cc='+cc)); A,B2=[pd.Series(np.mean([X[k] for k in g],0),idx) for g in (pk[:10],pk[10:])]
    Z=pd.concat(dict(stack=stk,A=A,B=B2,nb=nb,q=qq),axis=1).dropna(); Z['bk']=(Z.A+Z.B)/2; print('\ncost/side',cc,'(saved noise band is at 1bp)',Z.index[0].date(),Z.index[-1].date(),len(Z)); print(Z.corr().round(2).to_string())
    T=Z['stack']
    for l,r in (('stack',T),('noise alone',Z.nb),('timed alone',Z.A),('breakout alone',Z.B),('basket alone',Z.bk),('+0.5 noise',T+.5*Z.nb),('+1x basket',T+Z.bk),('+0.5 noise +1x timed',T+.5*Z.nb+Z.A),('+0.5 noise +0.5x timed',T+.5*Z.nb+.5*Z.A),('80/20 basket',.8*T+.2*Z.bk)): print(f'{l:24}',m(r),'|',m(r[:'2022']),'|',m(r['2023':]))
    d=Z.A.sort_values(); print('timed: without best 5%% of days sum %.1f%%, all %.1f%%'%(d[:-int(.05*len(d))].sum()*100,d.sum()*100)); d=Z.bk.sort_values(); print('basket: without best 5%% of days sum %.1f%%, all %.1f%%'%(d[:-int(.05*len(d))].sum()*100,d.sum()*100))
