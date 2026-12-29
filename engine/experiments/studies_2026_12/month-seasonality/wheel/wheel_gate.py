"""Month rules on the live QQQ wheel, replayed on real QQQ option quotes 2011-2025 (engine: ../qqq-put-resale/live-wheel/live.py, puts sized by
MULT[day]). Sets chosen on 2011-2019, judged on Mar 2020 - Dec 2025. Then the repo's own saved wheel equity 2020-2026 moved to T-bills."""
import sys,itertools;sys.argv=['x','opt/qqq','data/ndx.csv','data/vxn.csv','data/tb.csv','out'];sys.path.insert(0,'w')
import live_m as L,iterate as t,numpy as np,pandas as pd,multiprocessing as mp
G,IX,N=L.G,L.IX,L.N;P={'2011-19':(L.at('2011-04-01'),L.at('2020-01-01')),'2020-25':(L.at('2020-03-02'),N)};mo=IX.month.values
q=pd.read_pickle('/home/user/jan/px/QQQ.pkl').a;qm=q.groupby(q.index.to_period('M')).last();below=(qm<qm.rolling(10).mean()).shift(1).reindex(IX.to_period('M')).fillna(False).astype(bool).values
def go(a):
    on,size,per,skip=a;L.MULT=np.where(on,size,1.);A,B=P[per];e,na,_,_=L.run('live',skip,A,B);L.MULT=None;s=t.stats(e,G,A,B);return s['cagr'],s['sharpe'],s['dd'],na
f=lambda s:"%5.1f%% / %.2f / %5.1f%% (%d assigned)"%s
if __name__=='__main__':
    pool=mp.get_context('fork').Pool(4);sets=list(itertools.combinations(range(1,13),3))
    z=lambda ms:np.isin(mo,ms)
    # wheel's own month returns in 2011-19 choose the worst three
    A,B=P['2011-19'];e=pd.Series(L.run('live',0,A,B)[0],IX[A:B]);m=e.groupby(e.index.to_period('M')).last().pct_change().dropna();mm=m.groupby(m.index.month).mean()*100
    A,B=P['2020-25'];e2=pd.Series(L.run('live',0,A,B)[0],IX[A:B]);m2=e2.groupby(e2.index.to_period('M')).last().pct_change().dropna();mm2=m2.groupby(m2.index.month).mean()*100
    print('wheel mean month % 2011-19',mm.round(2).to_dict());print('wheel mean month % 2020-25',mm2.round(2).to_dict());print('correlation of month means',round(mm.corr(mm2),2));w3=list(mm.sort_values().index[:3])
    R={'live wheel, no month rule':(np.zeros(N,bool),1.)}
    for n,on in(('Sep',z([9])),('Feb/Jun/Sep',z([2,6,9])),('Feb/Jun/Sep below 10-month avg',z([2,6,9])&below),(f'worst 3 of 2011-19 {w3}',z(w3))):
        R['no new puts: '+n]=(on,0.);R['half-size puts: '+n]=(on,.5)
    print('\nCAGR / Sharpe / worst drop. earnings pause off(0) or approximated(1)')
    for skip in(0,1):
        J=[(on,s,p,skip) for on,s in R.values() for p in P];o=pool.map(go,J)
        for i,n in enumerate(R): print(skip,f"{n:52s}",f(o[2*i]),'|',f(o[2*i+1]))
    print()
    T=pool.map(go,[(z(c),0.,p,0) for c in sets for p in P],chunksize=10);tr=np.array(T[0::2])[:,:3].astype(float);te=np.array(T[1::2])[:,:3].astype(float)
    b=[np.array(go((np.zeros(N,bool),1.,p,0))[:3]) for p in P]
    k=tr[:,1].argmax();print('all 220 sets of three no-put months: beat plain wheel Sharpe 2011-19 %d, 2020-25 %d; CAGR 2020-25 %d; median 2020-25 %.1f%% / %.2f'%((tr[:,1]>b[0][1]).sum(),(te[:,1]>b[1][1]).sum(),(te[:,0]>b[1][0]).sum(),*np.median(te[:,:2],0)))
    print('best set of 2011-19',sets[k],tr[k].round(2),'-> 2020-25',te[k].round(2),'| Sharpe rank correlation',round(pd.Series(tr[:,1]).corr(pd.Series(te[:,1]),method='spearman') if 0 else pd.Series(tr[:,1]).rank().corr(pd.Series(te[:,1]).rank()),2),'| Feb/Jun/Sep percentile in 2020-25 %.0f'%((te[:,1]<te[sets.index((2,6,9)),1]).mean()*100))
    print('days flagged Feb/Jun/Sep below average, months:',{p:sorted({str(x) for x in IX[a:b_][(z([2,6,9])&below)[a:b_]].to_period('M')}) for p,(a,b_) in P.items()})
    # repo's saved wheel equity, whole account to T-bills in the month, 0.05% per switch
    W=pd.read_csv('/home/user/willmtl/midas6/backend/_wheel_equity.csv',index_col=0,parse_dates=True).wheel;r=W.pct_change().dropna();rf=(pd.read_pickle('/home/user/jan/px/^IRX.pkl').a/100/252).reindex(r.index).ffill()
    bl=(qm<qm.rolling(10).mean()).shift(1).reindex(r.index.to_period('M')).fillna(False).astype(bool).values;M=r.index.month
    def s2(x): e=(1+x).cumprod();y=x-rf;return "%5.1f%% / %.2f / %5.1f%%"%((e.iloc[-1]**(252/len(x))-1)*100,y.mean()/y.std()*252**.5,(e/e.cummax().clip(lower=1)-1).min()*100)
    print('\nrepo saved wheel equity, 2020-03 to 2026-12, T-bills in flagged months:')
    for n,on in(('no month rule',np.zeros(len(r),bool)),('Sep',M==9),('Feb/Jun/Sep',np.isin(M,[2,6,9])),('Feb/Jun/Sep below 10-month avg',np.isin(M,[2,6,9])&bl),(f'worst 3 of 2011-19 {w3}',np.isin(M,w3))):
        on=pd.Series(on,r.index);x=r.where(~on,rf)-on.astype(int).diff().abs().fillna(0)*.0005;print(f"  {n:45s}",s2(x))
