"""usage: wheel_test.py YAHOO_DIR QQQ_CHAINS MIDAS6 SIGNALS RES.pkl PART(A|B)   (PYTHONPATH: midas6 main + this folder)"""
import sys,numpy as np,pandas as pd,multiprocessing as mp
sig,res,part=sys.argv[4:7];sys.argv=sys.argv[:4];import wheel_replay as A,types
S=pd.read_pickle(sig).reindex(A.ix).fillna(False).astype(bool);sess=pd.DatetimeIndex(A.sess);P=A.P
def f(e): return ' | '.join('%5.1f / %.2f / %5.1f'%A.st(e,*P[p]) for p in('tune','held','all'))
def base(cap): return A.W.wheel(A.bt,'QQQ',A.calls,True,pd_=.20,dte=7,exp_same=True,cd=.5,cap=cap,puts=A.ok,fill=.5)
if part=='A':
    z=pd.read_pickle(res);RR,D=z['RR'],z['D']
    for cap in(200000,1e6):
        e,log=base(cap);idle=pd.Series(e.attrs['idle']);raw=idle.copy()
        for l in log:                                            # a put resold on the expiry close is not yet taken out of 'idle'
            if l[1]=='sold P':
                c=l[2]*100*e.attrs['n'][l[0]]
                if idle[l[0]]>=c: idle[l[0]]-=c
        fr=idle/e;print(f"\nwheel ${cap:,.0f}: free cash % of account mean {100*fr.mean():.1f} median {100*fr.median():.1f} | days with room for one $73k put today {100*(idle>=73000).mean():.0f}% | days fully free {100*(fr>.95).mean():.0f}% | repo's 'idle' without the same-close fix {100*(raw/e).mean():.1f}")
        print('  CAGR / Sharpe / worst drop:      tune 2020-22 | held 2023-25 | all');print('  plain wheel            ',f(e))
        for nm,K in(('10 delta, skip low gamma',(1,.10,0,'gex>1/3','bills')),('16 delta, every day',(1,.16,0,'always','bills'))):
            for how in('whole','fraction'):
                pnl=pd.Series(0.,e.index);n_=0;w=0;sk=0
                for i,j,k,b,r in RR[K][2]:
                    d,x=D[i],D[j]
                    if d not in idle.index or x not in pnl.index: continue
                    n=max(idle[d],0)/(k*100);n=np.floor(n) if how=='whole' else n
                    if n>0: pnl[x]+=r*k*100*n;n_+=1;w=min(w,r*k*100*n/e[d])
                g=e+pnl.cumsum();print(f"  + {nm:25s}{how:9s}",f(g),f"| trades {n_}, added ${pnl.sum():,.0f}, worst night {100*w:.2f}%")
            fre=[r for i,j,k,b,r in RR[K][2] if D[i] in idle.index and fr[D[i]]>.5];oth=[r for i,j,k,b,r in RR[K][2] if D[i] in idle.index and fr[D[i]]<=.5]
            print(f"    per trade: on free-cash days {1e4*np.mean(fre):.1f} bp (n {len(fre)}), other days {1e4*np.mean(oth):.1f} bp (n {len(oth)})")
else:
    N=pd.Series(True,A.ix);srt=None
    c,m=A.q.adj,A.spy.adj;hold_dn=(c<A.ema(c,50))                 # 'calls also': below the 50-day average, signal instead of the momentum and red-day legs
    U={'no new puts':lambda s:dict(puts=A.ok&~s),'0.30-delta puts':lambda s:dict(pd_=A.D(s,.30)),'0.12-delta puts':lambda s:dict(pd_=A.D(s,.12)),'no calls':lambda s:dict(calls=A.calls&~s),
       'calls also':lambda s:dict(calls=A.calls|(s&hold_dn)),'roll only on':lambda s:dict(roll=s),'sell shares':lambda s:dict(exit=s)}
    def job(a):
        n,u,k=a;s=S[n]
        if k: L=len(sess);s=pd.Series(np.r_[s.values[:-L],np.roll(s.values[-L:],k)],A.ix)
        e=A.go(**U[u](s))[0];return [*A.st(e,*P['tune']),*A.st(e,*P['held'])]
    b=A.go()[0];B=[*A.st(b,*P['tune']),*A.st(b,*P['held'])];[A.go(pd_=x) for x in(.12,.30)]
    J=[(n,u,0) for n in S for u in U]
    with mp.get_context('fork').Pool(4) as p:
        R=pd.DataFrame(p.map(job,J,chunksize=2),index=pd.MultiIndex.from_tuples([j[:2] for j in J]),columns=['tC','tS','tD','hC','hS','hD'])
        print('plain wheel tune %.1f/%.2f/%.1f held %.1f/%.2f/%.1f'%tuple(B));R['both']=(R.tC>B[0])&(R.tS>B[1])&(R.hC>B[3])&(R.hS>B[4]);print(R.round(2).to_string())
        print('better in tune on CAGR and Sharpe:',R.index[(R.tC>B[0])&(R.tS>B[1])].tolist());ps=R.index[R.both].tolist();print('better in both periods:',ps)
        rng=np.random.default_rng(0)
        for n,u in ps or [R.tS.idxmax()]:
            z=np.array(p.map(job,[(n,u,int(k)) for k in rng.integers(20,len(sess)-20,120)],chunksize=4));a=R.loc[(n,u),['tC','tS','hC','hS']].values.astype(float)
            print(n,'/',u,'share of 120 shifted copies at least as good (tune CAGR, Sharpe, held CAGR, Sharpe) %',(100*(z[:,[0,1,3,4]]>=a).mean(0)).round())
