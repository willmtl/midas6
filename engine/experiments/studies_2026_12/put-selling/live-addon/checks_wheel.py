"""usage: checks_wheel.py YAHOO QQQ MIDAS6 SIGNALS early|near|family [seed]"""
import sys,os,numpy as np,pandas as pd,multiprocessing as mp
sig,part=sys.argv[4:6];seed=int(sys.argv[6]) if len(sys.argv)>6 else 0;sys.argv=sys.argv[:4]
import wheel_replay as A
S0=pd.read_pickle(sig);S=S0.reindex(A.ix).fillna(False).astype(bool);sess=pd.DatetimeIndex(A.sess);f=lambda e:'%5.1f / %.2f / %5.1f'%A.st(e,None,None)
if part=='early':
    b,lb=A.go();print('Jun 2016 to Feb 2020: QQQ',f(A.q.adj.reindex(A.S.index)),'| plain wheel',f(b),'| calls sold',sum(l[1]=='sold C' for l in lb))
    for nm,k in(('no puts on high gamma',dict(puts=A.ok&~S['high gamma'])),('no calls when next-day puts are cheap',dict(calls=A.calls&~S['put cheap'])),('both',dict(puts=A.ok&~S['high gamma'],calls=A.calls&~S['put cheap']))):
        e,l=A.go(**k);print(f'  {nm:40s}',f(e),'| calls sold',sum(x[1]=='sold C' for x in l))
    for off in(20,40,60,80,100,120):                             # other start dates
        i=A.sess[off];A.bt.sessions=A.sess[off:];r=[A.go(**k)[0] for k in({},dict(calls=A.calls&~S['put cheap']),dict(puts=A.ok&~S['high gamma']))];print('   start',i.date(),' plain',f(r[0]),' cheap/no calls',f(r[1]),' high gamma/no puts',f(r[2]))
if part=='near':
    R=pd.read_pickle(sig.replace('signals','ranks')).reindex(A.ix);P=A.P;g=lambda e:' | '.join('%5.1f / %.2f / %5.1f'%A.st(e,*P[p]) for p in('tune','held'))
    b,lb=A.go();print('plain',g(b),'calls sold',sum(l[1]=='sold C' for l in lb))
    for c in(.2,.25,.333,.4,.5):
        e,l=A.go(calls=A.calls&~(R.ratio<c));e2,_=A.go(puts=A.ok&~(R.gex>1-c));print(f'cutoff {c}: cheap/no calls',g(e),'calls sold',sum(x[1]=='sold C' for x in l),'  high gamma/no puts',g(e2))
    x=S['put cheap'];e,l=A.go(calls=A.calls&~x);k=lambda L:{(str(a[0].date()),a[2]) for a in L if a[1]=='sold C'};print('calls dropped',sorted(k(lb)-k(l)));print('calls added',sorted(k(l)-k(lb)))
    y=lambda e:(e.groupby(e.index.year).last()/e.groupby(e.index.year).first()-1).mul(100).round(1).to_dict();print('by year plain',y(b),'\n        rule ',y(e))
if part=='family':
    P=A.P;D=A.D;L=len(sess);U=[lambda s:dict(puts=A.ok&~s),lambda s:dict(pd_=D(s,.30)),lambda s:dict(pd_=D(s,.12)),lambda s:dict(calls=A.calls&~s),lambda s:dict(calls=A.calls|(s&(A.q.adj<A.ema(A.q.adj,50)))),lambda s:dict(roll=s),lambda s:dict(exit=s)]
    b=A.go()[0];B=[*A.st(b,*P['tune']),*A.st(b,*P['held'])];[A.go(pd_=x) for x in(.12,.30)]
    def job(k):
        n=0;big=0
        for c in S:
            s=pd.Series(np.r_[S[c].values[:-L],np.roll(S[c].values[-L:],k)],A.ix)
            for u in U:
                e=A.go(**u(s))[0];t=[*A.st(e,*P['tune']),*A.st(e,*P['held'])];n+=t[0]>B[0] and t[1]>B[1] and t[3]>B[3] and t[4]>B[4];big+=t[0]>B[0]+3.4 and t[1]>B[1]+.09 and t[3]>B[3]+4 and t[4]>B[4]+.11
        return n,big
    ks=np.random.default_rng(5).integers(20,L-20,32)
    with mp.get_context('fork').Pool(4) as p: r=np.array(p.map(job,[int(k) for k in ks],chunksize=1))
    print('32 time-shifted reruns of all 42 rules: passes per rerun mean %.1f, reruns with at least 2 passes %.0f%%, reruns with a pass as large as the cheap-put rule %.0f%%'%(r[:,0].mean(),100*(r[:,0]>=2).mean(),100*(r[:,1]>0).mean()))
