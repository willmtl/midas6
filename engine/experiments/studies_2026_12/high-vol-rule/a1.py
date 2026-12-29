from an import *
u=D[D.t=="UUUU"].iloc[-1]; print(u[["d","ret","s60","vol","dd","rs","vr","adv","cl"]].to_dict())
hv=D.vol>=.6; lv=D.vol<.4; mv=(D.vol>=.4)&hv.eq(False)
print("HV: names",D[hv].t.nunique(),"days",hv.sum())
def rule(k=1.5,f=.04,deep=-.5): 
    ok=D.ret>=np.fmax(f,k*D.s60)
    return ok&(((D.dd>-.4)&D.dip35&D.up35)|((D.dd<=-.4)&(D.dd>deep)&D.dip30&D.up30))
print("\n1 current rule by vol"); rep({"vol<40":rule()&lv,"40-60":rule()&mv,"60-80":rule()&hv&(D.vol<.8),"80+":rule()&(D.vol>=.8),"60+":rule()&hv,"60+ vol1.3x":rule()&hv&(D.vr>=1.3)})
print("\n1b same, live pullback entry"); rep({"vol<40":rule()&lv,"40-60":rule()&mv,"60+":rule()&hv},"pb")
print("\n2 day size, 2nd dip rule, HV")
rep({f"max({f:.0%},{k}s)":rule(k,f)&hv for f,k in((.04,0),(.04,1),(.04,1.5),(.04,2),(.06,0),(.08,0),(.08,1.5),(.1,0))})
print("\n3 extend depth: 2nd dip (30) + RSI up 30 + 1.5s day, HV"); base=D.ret>=np.fmax(.04,1.5*D.s60)
for lab,cr in(("dip30 cross30",D.dip30&D.up30),("dip35 cross35",D.dip35&D.up35)):
    print(lab); rep({b:cr&base&hv&(D.db==b) for b in sorted(D.db.unique())})
print("\n4 crash RSI first<25, HV"); cr=(D.rs<25)&(D.rp>=25)
rep({b:cr&hv&(D.db==b) for b in sorted(D.db.unique())}); rep({"all<=-50 20/21":cr&hv&(D.dd<=-.5),"vol1.3":cr&hv&(D.dd<=-.5)&(D.vr>=1.3)}); rep({"10/63":cr&hv&(D.dd<=-.5)},"r10"); rep({"hold63":cr&hv&(D.dd<=-.5)},"h63")
print("\n5 UUUU-like: up day, RSI already 50-70, by depth, HV"); 
rep({f"{b} {k}s":hv&(D.db==b)&(D.rs.between(50,70))&(D.ret>=np.fmax(.04,k*D.s60)) for b in sorted(D.db.unique()) for k in(0,1.5)})
print("\nbaseline any HV day"); print((100*D[hv].groupby(["db","era"])[["r20","r10","h21","h63"]].mean()).round(1)); print((100*D[hv].groupby(["db","era"])[["r20","h63"]].median()).round(1))
