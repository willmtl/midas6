import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from w1 import *
print("volume split, live-like 4% rule, pullback entry, 2006-20 | 2021-26")
P["m"]=P.d.dt.to_period("M"); B=cool(P[P.pb.notna()])
for lo,hi in((0,1),(1,1.3),(1.3,1.6),(1.6,99),(0,1.3),(1.3,99)):
    print(f"{lo}-{hi}",*[f"n {len(g)} mean {100*g.pb.mean():+.1f} win {100*(g.pb>0).mean():.0f} bad {100*(g.pb<=-.1).mean():.0f}" for q in(B.d<"2021",B.d>="2021") for g in[B[q&(B.vr>=lo)&(B.vr<hi)]]],sep=" | ")
rng=np.random.default_rng(0)
for e,q in(("06-20",B.d<"2021"),("21-26",B.d>="2021"),("all",B.d>"2000")):
    g=B[q]; ms=[z for _,z in g.groupby("m")]; d=[]
    for _ in range(2000):
        z=pd.concat([ms[j][["pb","vr"]] for j in rng.integers(0,len(ms),len(ms))]); d.append(z.pb[z.vr>=1.3].mean()-z.pb[z.vr<1.3].mean())
    print("high minus low volume, months resampled",e,np.round(100*np.nanpercentile(d,[5,50,95]),1),"P<=0",round(np.mean(np.array(d)<=0),3))
T={"base 6% x5":side(mk(r4&L,1),.2,21,.06,5)}
for v in(1.0,1.15,1.3,1.5): T[f"vol>={v} 6% x5"]=side(mk(r4&L&(X.vr>=v),1),.2,21,.06,5)
T["vol>=1.3 8% x5"]=side(mk(r4&L&(X.vr>=1.3),1),.2,21,.08,5)
T["low volume only"]=side(mk(r4&L&(X.vr<1.3),1),.2,21,.06,5)
for bn in("wheel","stack"):
    b=bases[bn].reindex(CAL).dropna(); i=np.array([POS[d] for d in b.index]); r=b.pct_change().fillna(0).values; per=[i<N,CAL[i]<"2024",CAL[i]>="2024"]
    print("\n"+bn,*[st(r[p]) for p in per])
    for n,(x,inv) in T.items(): z=r+x[i]; print(f"{n:20}",*[st(z[p]) for p in per],"| sleeve alone excess Sharpe 06-20, 21+: %.2f %.2f"%(sh(x[(CAL>='2006-06')&(CAL<'2021')]),sh(x[CAL>='2021'])),sep="  ")
