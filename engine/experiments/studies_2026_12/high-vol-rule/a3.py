from an import *
D=pd.read_pickle("days2.pkl"); import an; an.D=D
hv=D.vol>=.6; cr=(D.rs<25)&(D.rp>=25)&(D.dd<=-.5)
spy=pd.read_pickle("px/SPY.pkl"); S=pd.DataFrame({"o":spy.o.shift(-1),"c21":spy.c.shift(-21),"c63":spy.c.shift(-63)}); D["s21"]=(S.c21/S.o-1).reindex(D.d).values; D["s63"]=(S.c63/S.o-1).reindex(D.d).values
print("threshold"); 
for x in("r10","r20"): print(x); rep({f">={k}":cr&hv&(D.cl7>=k) for k in(5,10,15,20,30,50)},x)
print("volume filter"); rep({">=10 vol1.3":cr&hv&(D.cl7>=10)&(D.vr>=1.3),">=10 vol<1.3":cr&hv&(D.cl7>=10)&(D.vr<1.3)},"r10")
print("deeper"); rep({b:cr&hv&(D.cl7>=10)&(D.db==b) for b in D.db.unique()},"r10")
g=cool(D[cr&hv&(D.cl7>=10)]); h=cool(D[cr&hv&(D.cl7<10)])
for n,z in(("washout",g),("lone",h)):
  for e,y in z.groupby("era"):
    y=y[y.r10.notna()]; mm=y.groupby("m").r10.mean(); L=y.r10[y.r10<0]
    print(n,e,"n",len(y),"tick",y.t.nunique(),"months",len(mm),"pos",(mm>0).sum(),"win",round(100*(y.r10>0).mean(),1),"hit10 %",round(100*(y.r10>=.0999).mean(),1),"mean",round(100*y.r10.mean(),2),"monthmean",round(100*mm.mean(),2),"loser avg",round(100*L.mean(),1),"worst",round(100*y.r10.min(),1),"meddays",y.k10.median(),"lo21 med",round(100*y.lo21.median(),1),"h63",round(100*y.h63.mean(),1),"spy63",round(100*y.s63.mean(),1),"r20",round(100*y.r20.mean(),1),"spy21",round(100*y.s21.mean(),1))
y=g[(g.era=="21+")&g.r10.notna()]; print(y.groupby("m").agg(n=("r10","size"),r10=("r10","mean"),win=("r10",lambda a:(a>0).mean()),r20=("r20","mean"),cl=("cl7","median")).round(2).to_string())
for e,y in g[g.r10.notna()].groupby("era"):
    w=y.r10.mean()-.005; print(e,"share of extra -80% wipeouts that erases edge after 0.5% cost:",round(100*w/(w+.8),1),"%")
print("2025+ still-open washout trades excluded:",g.r10.isna().sum())
U="UUUU CCJ UEC DNN NXE URG UROY LEU MP".split()
z=D[D.t.isin(U)]
print("\nuranium"); z1=cool(z[cr.loc[z.index]&hv.loc[z.index]]); z1["wash"]=z1.cl7>=10
print(z1.groupby("wash")[["r10","r20","h63"]].agg(["size","mean","median"]).round(3).to_string())
print("\nUUUU signals"); print(cool(D[(D.t=="UUUU")&cr])[["d","dd","rs","vol","vr","cl7","r10","k10","r20","h63"]].round(2).to_string())
b=pd.read_pickle("px/UUUU.pkl"); i=b.index; print(b.loc["2026-11-10":"2026-12-02",["o","h","l","c"]].round(2).to_string())
last=D.d.max(); print("last",last); s=D.drop_duplicates("d").set_index("d").cl7.sort_index().tail(35); print(s.to_string())
R=cool(D[cr&hv]); R=R[R.d>="2026-12-14"]; print(R[["t","d","dd","rs","vr","cl7"]].round(2).to_string())
print("vol UUUU low needed RSI<25?")
import sys; sys.path.insert(0,"lib"); from rule import rsi
c=b.c.values
for p in(6.5,6,5.75,5.5,5.25,5,4.75,4.5,4): print(p,round(rsi(pd.Series(np.r_[c,p]))[-1],1),end=" | ")
