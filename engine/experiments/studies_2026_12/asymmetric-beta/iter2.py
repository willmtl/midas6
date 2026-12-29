"""Round 2. Variants fixed in advance; TRAIN <2018, TEST >=2018. Every variant is printed."""
import sys,ast
from study import *
W=int(sys.argv[1])
def cbeta(mask,n=120,mp=35):
    r=R.where(mask,axis=0);x=rq.where(mask);X=pd.DataFrame({k:x for k in R}).where(r.notna());ro=lambda z:z.rolling(n,min_periods=mp).mean()
    mx=ro(X);return (ro(r*X)-ro(r)*mx)/(ro(X*X)-mx**2)
dn=cbeta(rq<0).shift(W);up=cbeta(rq>0).shift(W)
gap=dn-up
ma=(A/A.rolling(200).mean()-1);mom=(A.shift(W)/A.shift(126)-1)
vr=V.rolling(W).mean()/V.rolling(60).median().shift(W)
tv=R.rolling(120).std().shift(W)
D=build(W,-.03);ix=D.set_index(['d','k']).index
def add(n,x):D[n]=x.stack().reindex(ix).values
for n,x in dict(gap=gap,dn=dn,up=up,ma=ma,mom=mom,vr=vr,tv=tv).items():add(n,x)
src=ast.parse(open('/home/user/willmtl/midas6/sector_holdings.py').read())
H=next(ast.literal_eval(n.value) for n in src.body if isinstance(n,ast.Assign) and n.targets[0].id=='HOLDINGS')
sec={}
for s,v in H.items():
    for k in (v if isinstance(v,(list,tuple,set)) else sum([list(z) for z in v.values() if isinstance(z,(list,tuple))],[]) if isinstance(v,dict) else []):
        k=k[0] if isinstance(k,(tuple,list)) else k
        sec.setdefault(str(k),s)
D['sec']=D.k.map(sec);D['scap']=D.groupby(['d','sec']).cap.transform('median').where(D.groupby(['d','sec']).cap.transform('count')>=5)
D['gq']=D.groupby('d').gap.rank(pct=True);D['mq']=D.groupby('d').mom.rank(pct=True)
D['ep']=D.d.map(episodes(D.d.unique()))
F=first(D).copy();S=F.cap<=.5
heldep=set(zip(F[S].k,F[S].ep));F['rep']=[(k,e-1) in heldep for k,e in zip(F.k,F.ep)]
N=F.cap.between(.5,1.5)
V_={'all held up':(S,N),'above 200d avg':(S&(F.ma>0),N&(F.ma>0)),'below 200d avg':(S&(F.ma<=0),N&(F.ma<=0)),
'high volume':(S&(F.vr>1.3),N&(F.vr>1.3)),'quiet volume':(S&(F.vr<1),N&(F.vr<1)),'repeat hold-up':(S&F.rep,N),'first-time hold-up':(S&~F.rep,N),
'no one-day jump':(S&(F.mx<=2*F.rs),N),'rose outright':(F.sr>0,N),'sector fell normally':(S&F.scap.between(.7,1.3),N&F.scap.between(.7,1.3)),
'sector held up too':(S&(F.scap<=.6),N),'strong 6m momentum':(S&(F.mq>.7),N&(F.mq>.7)),
'low down/up beta gap (any)':(F.gq<=.2,F.gq.between(.2,.8)),'high down/up beta gap (any)':(F.gq>=.8,F.gq.between(.2,.8)),'held up + low gap':(S&(F.gq<=.3),N)}
print(f'### W{W} episodes {F.ep.nunique()}')
for n,(a,b) in V_.items():
    l=f'{n:30s} n={a.sum():5d}'
    for h in(5,20):
        s=(F[a].groupby('d')[f'x{h}'].mean()-F[b].groupby('d')[f'x{h}'].mean()).dropna()
        for p,z in(('TR',s[s.index<'2018']),('TE',s[s.index>='2018'])):l+=f' | {h}d {p} {z.mean()*100:+.2f} t{t(z):+.1f}'
    print(l)
# put seller: moves in units of own prior vol, same-date
sg=F.tv*np.sqrt(20);F['l1']=(F.f20<-sg).astype(float).where(F.f20.notna());F['l2']=(F.f20<-1.5*sg).astype(float).where(F.f20.notna())
F['put']=(-(F.f20+.05)).clip(lower=0).where(F.f20.notna());fv=(R.rolling(20).std().shift(-20)).stack().reindex(F.set_index(['d','k']).index).values;F['vr20']=fv/F.tv
for c in('l1','l2','put','vr20'):
    a=F[S].groupby('d')[c].mean();b=F[N].groupby('d')[c].mean();s=(a-b).dropna();print('PUT',c,round(a.mean(),4),round(b.mean(),4),f't={t(s):+.1f}')
if W==3:
    # structural asymmetry, monthly, whole sample: down/up beta gap quintiles -> next 21d beta-adjusted
    b,_,_=beta(0);G=gap.shift(-W);ok=(DV>50e6);me=idx[260::21];rows=[]
    for i,d in enumerate(me[:-1]):
        e=me[i+1];x=pd.DataFrame({'g':G.loc[d],'dn':dn.shift(-W).loc[d] if 0 else np.nan,'r':A.loc[e]/A.loc[d]-1-b.loc[d]*(q[e]/q[d]-1)})[ok.loc[d]].dropna(subset=['g','r'])
        if len(x)<50:continue
        qn=pd.qcut(x.g,5,labels=False);rows.append(x.r.groupby(qn).mean().rename(d))
    M=pd.concat(rows,axis=1).T;print('GAP quintiles monthly',(M.mean()*100).round(2).tolist());s=M[0]-M[4]
    for p,z in(('TR',s[s.index<'2018']),('TE',s[s.index>='2018'])):print(' low-high gap',p,round(z.mean()*100,2),f't={t(z):+.1f} n={len(z)}')
    # does the gap persist?
    c=[G.loc[d][ok.loc[d]].rank().corr(G.loc[idx[idx.get_loc(d)+126]].rank()) for d in idx[300:-130:63]];print('gap rank persistence 6m',round(np.nanmean(c),3))
F.to_pickle(f'data/F{W}.pkl')
