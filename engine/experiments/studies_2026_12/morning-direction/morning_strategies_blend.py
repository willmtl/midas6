import sys; src=open(sys.argv[6]).read().split("if __name__=='__main__'")[0]
base=None
for cc in ('1e-4','2e-4','3e-4'):
    exec(src.replace('Cc=1e-4','Cc='+cc))
    if base is None: base=R.copy()   # selection frozen at base cost, 2016-2020 only
    pk={f:list(base[(base.fam==f)&(base.n_tr>=100)].nlargest(10,'sh_tr').name) for f in 'ABC'}
    a,b=[np.mean([X[n] for n in pk[f]],0) for f in 'AB']; top=X[pk['C'][0]]; bk=(a+b)/2
    yrs=idx.year.values
    def line(n,r):
        be=np.cov(r[ho],day[ho])[0,1]/day[ho].var(); e=r[ho]-be*day[ho]
        print(cc,n,'| train S %.2f C %.1f | hold S %.2f C %.1f DD %.0f vol %.1f | all S %.2f C %.1f DD %.0f | alpha t %.2f'%(S(r,tr),CG(r,tr)*100,S(r,ho),CG(r,ho)*100,DD(r[ho])*100,r[ho].std()*1587.45,S(r),CG(r)*100,DD(r)*100,e.mean()/e.std()*ho.sum()**.5))
        if cc=='1e-4': print('    ',{y:round((np.prod(1+r[yrs==y])-1)*100) for y in range(2016,2027)})
    line('QQQ',day); line('basket A+B',bk); line('basket x2',2*bk); line('QQQ + basket',day+bk); line('QQQ + 2x basket',day+2*bk); line('C top pick',top)
    k=day[ho].std()/(day+2*bk)[ho].std(); 
    if cc=='1e-4':
        rg=np.random.default_rng(1); N=ho.sum(); ix=(rg.integers(0,N,(4000,N//20+1))[:,:,None]+np.arange(20)).reshape(4000,-1)[:,:N]%N
        for n,r in (('QQQ+basket',day+bk),('C',top)):
            r1,r0=r[ho][ix],day[ho][ix]; d=r1.mean(1)/r1.std(1)*252**.5-r0.mean(1)/r0.std(1)*252**.5; print('   ',n,'Sharpe diff CI',np.percentile(d,[2.5,50,97.5]).round(2),'P>0 %.2f'%(d>0).mean())
        print('    basket corr QQQ %.2f, trades/day active share %.2f'%(np.corrcoef(bk,day)[0,1],(bk!=0).mean())); print(pk['A'],pk['B'])
    print('    share of variants with hold Sharpe > QQQ:',{f:round((R[R.fam==f].sh_ho>S(day,ho)).mean()*100) for f in 'ABC'},'CAGR > QQQ',{f:round((R[R.fam==f].cagr_ho>CG(day,ho)*100).mean()*100) for f in 'ABC'})
