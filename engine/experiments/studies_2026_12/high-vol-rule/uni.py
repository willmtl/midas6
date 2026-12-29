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
for t in set(X.t[cr|r4]):
    if t not in PX:
        b=rd5(t) if False else pd.read_pickle(("px5/" if os.path.exists(f"px5/{t}.pkl") else "px/")+t+".pkl"); b=b.reindex(CAL); c=b.c.ffill(); PX[t]=(b.o.fillna(c).values,b.h.fillna(c).values,c.values)
