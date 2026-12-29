import os,glob; from pf import *; import pf,build,m1,itertools
from an import cool
if not os.path.exists("days5.pkl"):
    L=[build.rows(os.path.basename(f)[:-4],pd.read_pickle(f)) for f in glob.glob("px5/*.pkl")]; pd.concat([x for x in L if x is not None and len(x)],ignore_index=True).to_pickle("days5.pkl")
A=pd.read_pickle("days5.pkl"); A=A[A.d.isin(POS)]; cl=pf.D.drop_duplicates("d").set_index("d").cl7; A["cl7"]=A.d.map(cl); 
X=pd.concat([pf.D,A],ignore_index=True)
iv={}; [iv.setdefault(t,[]).append((a,b)) for t,a,b in zip(m1.I.t,m1.I.a,m1.I.b)]
X=X[X.dd<=-.2]; mem=np.zeros(len(X),bool); 
for t,g in X.groupby("t").indices.items():
    d=X.d.values[g]; 
    for a,b in iv.get(t,[]): mem[g]|=(d>=np.datetime64(a))&(d<np.datetime64(b))
X["mem"]=mem; hv=X.vol>=.6; cr=(X.rs<25)&(X.rp>=25)&(X.dd<=-.5)
r4=(X.ret>=np.fmax(.04,1.5*X.s60))&(((X.dd>-.4)&X.dip35&X.up35)|((X.dd<=-.4)&(X.dd>-.5)&X.dip30&X.up30))
later={t for t in iv}; X["joined_later"]=~X.mem&X.t.isin({t for t,v in iv.items() if min(a for a,b in v)>pd.Timestamp("2006-06-01")})&(X.d.values<X.t.map({t:min(a for a,b in v) for t,v in iv.items()}).values)
print("per trade, next open, +10%/63d and +20%/63d not needed; r10 | r20 | h63 (mean%, win%)")
for n,s in(("panic10 vol60+",cr&hv&(X.cl7>=10)),("panic10 any vol",cr&(X.cl7>=10)),("4% vol60+",r4&hv),("4% any vol",r4)):
    for u,m in(("S&P member that day",X.mem),("joined S&P later",X.joined_later),("everything else",~X.mem&~X.joined_later)):
        for e,q in(("06-20",X.d<"2021"),("21-26",X.d>="2021")):
            g=cool(X[s&m&q]); print(f"{n:16}{u:22}{e} n {len(g):4} | "+" | ".join(f"{100*g[c].mean():+5.1f} {100*(g[c].dropna()>0).mean():3.0f}%" for c in("r10","r20","h63")))
for t in set(X.t[cr|r4]):
    if t not in PX:
        b=rd5(t) if False else pd.read_pickle(("px5/" if os.path.exists(f"px5/{t}.pkl") else "px/")+t+".pkl"); b=b.reindex(CAL); c=b.c.ffill(); PX[t]=(b.o.fillna(c).values,b.h.fillna(c).values,c.values)
R=[]
for nm,s,pb in(("panic10 vol60+",cr&hv&(X.cl7>=10),0),("panic10 any",cr&(X.cl7>=10),0),("panic25 vol60+",cr&hv&(X.cl7>=25),0),("4% vol60+ pullback",r4&hv,1),("4% any pullback",r4,1)):
  for u,m in(("full list",X.t.notna()),("members only",X.mem)):
    SIG["z"]=(X[s&m],pb); ENT["z"]=entries("z")
    for (tp,H),K in itertools.product(EX,(5,10,20)):
        q=sim("z",tp,H,K,"SPY200"); R.append((nm,u,tp,H,K)+stats(q[0],*TR)+stats(q[0],*TE)+(len(q[2]),))
R=pd.DataFrame(R,columns="sig uni tp H K c0 s0 dd0 c1 s1 dd1 n".split()); R.to_pickle("mem.pkl"); pd.set_option("display.width",200)
print(R.groupby(["sig","uni"])[["c0","s0","dd0","c1","s1","dd1","n"]].median().round(2).to_string())
print("chosen on train"); print(R.loc[R.groupby(["sig","uni"]).s0.idxmax()].round(2).to_string(index=False))
h=X[cr&X.mem]; print("crash signals of members by year",h.groupby(h.d.dt.year).size().to_dict())
c=pd.read_pickle("cov.pkl"); 
for y in(2008,2009,2012,2016,2020,2022,2025):
    z=c[(c.a<=f"{y}-06-30")&(c.b>f"{y}-06-30")]; print(y,"members",len(z),"with prices",round((z.have>.5*z.need).mean(),2),end="; ")
