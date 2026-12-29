"""Live-like 4% rule (3% pullback entry, +20% / 21 sessions) by stock group."""
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from w1 import *
rk={}
for y in dv.index: rk[y+1]=dv.loc[y].dropna().rank(ascending=False)
Y=X.d.dt.year.values; R=np.array([rk[y].get(t,np.nan) if y in rk else np.nan for t,y in zip(X.t,Y)]); mem=X.mem.values
sets={n:set(open(W+"engine/experiments/swing_cluster/"+f).read().split()) for n,f in(("400","sp400.txt"),("600","sp600.txt"))}
G={"S&P top 100":mem&(R<=100),"S&P 101-200":mem&(R>100)&(R<=200),"S&P 201-500":mem&(R>200),"S&P 101-500":mem&(R>100),
 "today's S&P 400 mid":~mem&X.t.isin(sets["400"]).values,"today's S&P 600 small":~mem&X.t.isin(sets["600"]).values,"all outside S&P 500":~mem}
r4v=r4.values; v=X.vr.values; ret=X.ret.values; SP=pd.Series(sc,CAL); rng=np.random.default_rng(0)
print("per trade after 0.5% round trip: n, mean, win%, lose>=10%, months | sleeve 5x6%: excess Sharpe")
for g,m in G.items():
  for lab,f in(("4% rule",np.ones(len(X),bool)),("+ vol>=1.3x",v>=1.3),("+ 6% day",ret>=.06),("+ 6% day & vol>=1.3x",(ret>=.06)&(v>=1.3))):
    k=r4v&m&f; Z=X[k]; o=f"{g:22}{lab:22}"
    for a,b in(("2006-06","2021"),("2021","2027")):
        h=cool(Z[(Z.d>=a)&(Z.d<b)&Z.pb.notna()]); pb=h.pb-.005; mm=pb.groupby(h.d.dt.to_period("M")).agg(["sum","size"]).values
        bs=[(lambda q:q[:,0].sum()/q[:,1].sum())(mm[rng.integers(0,len(mm),len(mm))]) for _ in range(1000)] if len(mm)>3 else [0]
        o+=f" | n {len(h):4} {100*pb.mean():+5.1f} [{100*np.percentile(bs,5):+.1f},{100*np.percentile(bs,95):+.1f}] win {100*(pb>0).mean():3.0f} bad {100*(pb<=-.1).mean():3.0f} mo {len(mm):3}"
    x,_=side(mk(pd.Series(k,index=X.index),1),.2,21,.06,5); o+=f" | {sh(x[(CAL>='2006-06')&(CAL<'2021')]):+.2f} {sh(x[CAL>='2021']):+.2f}"
    if lab in("4% rule","+ vol>=1.3x"):
        b=wh.reindex(CAL).dropna(); i=np.array([POS[d] for d in b.index]); o+=" | wheel+ "+st(b.pct_change().fillna(0).values+x[i])
    print(o)
