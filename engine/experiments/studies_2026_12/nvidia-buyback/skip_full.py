"""Skip filter (5-session run-up >=8% or sector explains >=50% of the gap) in the rebuilt main model.
usage: skip_full.py <midas6> in.pkl btc.csv   needs flagged.txt (R = run-up, S = sector). Unknown flags are kept. 1,000 random skips, same count per period."""
src=open('full.py').read(); exec(src[:src.index("if __name__=='__main__':")])
F=pd.read_csv('flagged.txt',sep=' ',names=['ticker','filed','k'],parse_dates=['filed']); m=B.merge(F,on=['ticker','filed'],how='left'); assert len(m)==len(B); kk_=m.k.fillna('')
pass; inm=np.asarray((al_>=ix[0])&(al_<=ix[-1])); isp=np.asarray(al_<pd.Timestamp('2024-01-01'))
print('events in model',inm.sum())
R1,S1=kk_.str.contains('R').values,kk_.str.contains('S').values; pools={k:np.ones(len(B),bool) for k in ('run-up only','sector only','both rules')}
for LATE in (0,1):
    print('\n### LATE',LATE); base=run(); b0=show('live rule',base)
    for l,sk in (('run-up only',R1),('sector only',S1),('both rules',R1|S1)):
        sk=sk&inm; e=run(b=bbday(~sk)); s=show('skip: '+l,e,'n IS %d OOS %d'%((sk&isp).sum(),(sk&~isp).sum())); print('   delta',d(s,b0))
        x=e-base; print('   sum of daily differences %+.1f%%, without its 10 best days %+.1f%%'%(100*x.sum(),100*np.sort(x)[:-10].sum()),'| by year',{y:round(100*x[ix.year==y].sum(),1) for y in sorted(set(ix.year))})
        rng=np.random.default_rng(2); R=[]
        for _ in range(1000):
            k=np.zeros(len(B),bool)
            for q in (isp,~isp): k[rng.choice(np.flatnonzero(pools[l]&inm&q),(sk&q).sum(),replace=False)]=True
            R.append(st(run(b=bbday(~k))))
        R=np.array(R)
        print('   beats random skips (CAGR/Sharpe): '+', '.join('%s %.1f%%/%.1f%%'%(a,100*(s[i]>R[:,i]).mean(),100*(s[i+1]>R[:,i+1]).mean()) for a,i in (('all',0),('IS',3),('OOS',6),('ex-top10',9))))
