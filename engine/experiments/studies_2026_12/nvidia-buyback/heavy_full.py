"""4% trades sized up after heavy buybacks (>=5.22% of market value in 12 months, cut fixed on 2017-2023), rebuilt main model.
usage: heavy_full.py <midas6> in.pkl btc.csv   Random control keeps the number of sized-up trades per calendar year."""
src=open('full.py').read(); exec(src[:src.index("if __name__=='__main__':")])
H={'2020-03-12':'SBUX INTC CSCO','2020-03-17':'INTC WFC JPM UNP GS CSCO SBUX BAC','2020-03-19':'WFC BAC INTC','2020-03-23':'SBUX','2020-04-02':'JPM SBUX WFC GS BAC LRCX',
 '2022-07-01':'WFC','2022-10-07':'C','2022-10-10':'LRCX','2023-05-17':'GM','2023-08-21':'MRNA','2025-04-11':'PYPL ADBE'}
hs={(t,pd.Timestamp(k)) for k,v in H.items() for t in v.split()}
h=np.array([(t,x) in hs for t,x in zip(P.t,P.d_in)])&~t3; k=slots(ALL,20)
print('heavy trades matched',h.sum(),'of',len(hs),'| taken by the shares leg',(h&k).sum(),'| by year',P.d_in[h&k].dt.year.value_counts().sort_index().to_dict())
pool=~t3&k; yr=P.d_in.dt.year.values; tk=h&k
for LATE in (0,1):
    print('\n### LATE',LATE); b0=show('live rule',run()); z=np.where(h,1.5,1.); s=show('heavy 1.5x',run(z=z)); print('   delta',d(s,b0))
    z2=np.where(h&(yr!=2020),1.5,1.); s2=show('heavy 1.5x, not in 2020',run(z=z2)); print('   delta',d(s2,b0))
    rng=np.random.default_rng(1); R=[]
    for _ in range(1000):
        m=np.ones(len(P))
        for y in np.unique(yr[tk]): m[rng.choice(np.flatnonzero(pool&(yr==y)),(tk&(yr==y)).sum(),replace=False)]=1.5
        R.append(st(run(z=m)))
    R=np.array(R)
    for l,i in (('all',0),('2020-23',3),('2024+',6)): print('   %s: beats random CAGR %.1f%%, Sharpe %.1f%% | random median %.1f / %.2f'%(l,100*(s[i]>R[:,i]).mean(),100*(s[i+1]>R[:,i+1]).mean(),*np.median(R[:,i:i+2],0)))
