from an import *
import an
D=pd.read_pickle("days2.pkl"); an.D=D
hv=D.vol>=.6; dp=D.dd<=-.5; w=D.cl7>=10
rng=np.random.default_rng(0); D["u"]=rng.random(len(D))
for e in("pre","21+"):
    for n,m in(("any day",hv&dp),("any washout day",hv&dp&w),("washout, RSI>35",hv&dp&w&(D.rs>35)),("washout, RSI 25-35",hv&dp&w&D.rs.between(25,35)),("washout, RSI<25 first",hv&dp&w&(D.rs<25)&(D.rp>=25))):
        g=D[m&(D.era==e)&D.r10.notna()&(D.d<"2026-09-20")]; mm=g.groupby("m").r10.mean()
        print(f"{e:4} {n:24} n {len(g):6} win {100*(g.r10>0).mean():.0f} mean {100*g.r10.mean():+.1f} monthmean {100*mm.mean():+.1f} ({len(mm)} months)")
