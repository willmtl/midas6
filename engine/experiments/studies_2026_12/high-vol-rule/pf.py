"""Account simulation: K equal slots, daily mark-to-market, costs per side, idle money in T-bills / SPY / SPY only above its 200d average."""
import numpy as np,pandas as pd
rd=lambda t:pd.read_pickle(f"px/{t}.pkl")
SPY=rd("SPY"); CAL=SPY.index[SPY.index>="2005-01-03"]; SPY=SPY.reindex(CAL); N=len(CAL); POS={d:i for i,d in enumerate(CAL)}
IRX=rd("^IRX").c.reindex(CAL).ffill().bfill().values/100; RF=np.r_[0,IRX[:-1]]/252
so,sc=SPY.o.values,SPY.c.values; ON=np.r_[0,so[1:]/sc[:-1]-1]; IN=sc/so-1
UPT=np.r_[False,(SPY.c>SPY.c.rolling(200).mean()).values[:-1]]
D=pd.read_pickle("days2.pkl"); D=D[D.d.isin(POS)]
hv=D.vol>=.6; cr=(D.rs<25)&(D.rp>=25)&(D.dd<=-.5)
r4=(D.ret>=np.fmax(.04,1.5*D.s60))&(((D.dd>-.4)&D.dip35&D.up35)|((D.dd<=-.4)&(D.dd>-.5)&D.dip30&D.up30))
SIG={}
for k in(10,15,25): SIG[f"panic{k} vol60+"]=(D[cr&hv&(D.cl7>=k)],0); SIG[f"panic{k} all"]=(D[cr&(D.cl7>=k)],0)
for n,m in(("vol60+",hv),("calm",~hv),("all",hv|~hv)):
    SIG[f"4% {n}"]=(D[r4&m],0); SIG[f"4% {n} pullback"]=(D[r4&m],1)
SIG["crash no panic vol60+"]=(D[cr&hv&(D.cl7<10)],0)
need=sorted(set().union(*[set(g.t) for g,_ in SIG.values()])); PX={}
for t in need:
    b=rd(t).reindex(CAL); c=b.c.ffill().values; PX[t]=(b.o.fillna(b.c.ffill()).values,b.h.fillna(b.c.ffill()).values,c)
def entries(name):
    g,pb=SIG[name]; E={}
    for t,d,rs in zip(g.t,g.d,g.rs):
        i=POS[d]
        if pb:
            c=PX[t][2]; j=next((j for j in range(i+1,min(i+11,N)) if c[j]<=.97*c[i]),None)
            if j is None: continue
            i=j
        if i+1<N: E.setdefault(i+1,[]).append((rs,t))
    return E
ENT={n:entries(n) for n in SIG}; ENT["panic10 all + 4% calm"]={i:ENT["panic10 all"].get(i,[])+ENT["4% calm"].get(i,[]) for i in set(ENT["panic10 all"])|set(ENT["4% calm"])}
def sim(name,tp,H,K,idle,cost=.0025,rng=None,a=0,wipe=0):
    E=ENT[name]; cash=1.; pos={}; eq=np.ones(N); ex=np.zeros(N); tr=[]
    for i in range(a,N):
        h1=idle=="SPY" or (idle=="SPY200" and UPT[i]); h0=idle=="SPY" or (idle=="SPY200" and UPT[i-1])   # yesterday's holding earns the night, switch at the open, 0.05%
        on=(1+(ON[i] if h0 else RF[i]))*(1-.0005*(h1!=h0))-1; inn=IN[i] if h1 else 0.
        cash*=1+on
        if i in E:
            prev=eq[i-1] if i>a else 1.; L=sorted(set(E[i])) if rng is None else [E[i][j] for j in rng.permutation(len(E[i]))]
            for _,t in L:
                sz=min(prev/K,cash)
                if len(pos)>=K or t in pos or sz<.2*prev/K or not PX[t][0][i]>0: continue
                cash-=sz; o=PX[t][0][i]; dead=wipe and rng.random()<wipe
                pos[t]=[sz*(1-cost)/o,o,i,dead]
        cash*=1+inn; v=0
        for t in list(pos):
            sh,e,i0,dead=pos[t]; o,h,c=(x[i] for x in PX[t]); x=None
            if dead:
                if i-i0>=H-1: x=.2*e
                else: h=0;c=e*(1-.8*(i-i0+1)/H)
            elif tp and h>=e*(1+tp): x=max(e*(1+tp),o)
            if x is None and i-i0>=H-1: x=c
            if x is not None: cash+=sh*x*(1-cost); tr.append((i0,i,t,x/e*(1-cost)**2-1)); del pos[t]
            else: v+=sh*c
        eq[i]=cash+v; ex[i]=v/eq[i]
    return eq,ex,tr
def stats(eq,lo,hi):
    m=(CAL>=lo)&(CAL<=hi); i=np.flatnonzero(m); r=eq[i]/eq[i-1]-1; x=r-RF[i]; q=np.r_[1,np.cumprod(1+r)]
    return 100*(q[-1]**(252/len(r))-1),x.mean()/x.std()*252**.5,100*(q/np.maximum.accumulate(q)-1).min()
TR=("2006-06-01","2020-12-31"); TE=("2021-01-01","2026-12-24")
EX=[(.1,63),(.2,21),(.2,63),(None,21),(None,63)]
