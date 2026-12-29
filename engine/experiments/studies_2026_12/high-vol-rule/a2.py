from an import *
hv=D.vol>=.6; cr=(D.rs<25)&(D.rp>=25)&(D.dd<=-.5)
base=D.ret>=np.fmax(.04,1.5*D.s60)
up2=base&(((D.dd>-.4)&D.dip35&D.up35)|((D.dd<=-.4)&(D.dd>-.5)&D.dip30&D.up30))
# washout: scanner BUY signals with volume >=1.3x among ALL names in the 7 calendar days up to the signal, as % of names trading
sig=D[(cr|up2)&(D.vr>=1.3)].groupby("d").size()
spy=pd.read_pickle("px/SPY.pkl"); idx=spy.index
s=sig.reindex(pd.date_range(idx[0],idx[-1]),fill_value=0).rolling(7).sum()
D["cl7"]=s.reindex(D.d).values
q=pd.read_pickle("px/QQQ.pkl").c; D["q200"]=(q/q.rolling(200).mean()-1).reindex(D.d).values; D["q20"]=(q/q.rolling(20).mean()-1).reindex(D.d).values
vx=pd.read_pickle("px/^VIX.pkl").c if __import__("os").path.exists("px/^VIX.pkl") else None
D["vix"]=vx.reindex(D.d).values
D.to_pickle("days2.pkl")
v=D.vr>=1.3
print("A crash<25 HV by washout size"); it={"cl<5":cr&hv&(D.cl7<5),"5-10":cr&hv&D.cl7.between(5,9),"10-25":cr&hv&D.cl7.between(10,24),"25+":cr&hv&(D.cl7>=25)}
for x in("r20","r10","h63"): print(x); rep(it,x)
print("same, non-HV"); rep({"cl<10":cr&~hv&(D.cl7<10),"10+":cr&~hv&(D.cl7>=10)})
print("B HV crash filters"); rep({"vix>=25":cr&hv&(D.vix>=25),"vix<20":cr&hv&(D.vix<20),"q<200d":cr&hv&(D.q200<0),"q>200d":cr&hv&(D.q200>0),"age<2":cr&hv&(D.age<2),"age>=2":cr&hv&(D.age>=2),"vol>=.8":cr&hv&(D.vol>=.8),"vol.6-.8":cr&hv&(D.vol<.8)})
print("C up-day rule HV filters, and pullback");F={"base":up2&hv,"close top20":up2&hv&(D.cl>=.8),"top20+vol":up2&hv&(D.cl>=.8)&v,"top20 dd>-40":up2&hv&(D.cl>=.8)&(D.dd>-.4),"cl7>=10":up2&hv&(D.cl7>=10),"cl7<10":up2&hv&(D.cl7<10),"q<200":up2&hv&(D.q200<0),"q<20":up2&hv&(D.q20<0),"vix25":up2&hv&(D.vix>=25)}
rep(F); print("pullback"); rep(F,"pb")
print("D crash then first strong up day (RSI<30 within 10 sessions), HV dd<=-50")
D["was25"]=False
r=D.groupby("t").rs; D["mn10"]=r.transform(lambda z:z.shift().rolling(10,min_periods=1).min())
F={f"{k}s min{L}{n}":hv&(D.dd<=-.5)&(D.mn10<L)&(D.ret>=np.fmax(.04,k*D.s60))&w for k in(1,1.5,2) for L in(25,30) for n,w in(("",True),(" cl10",D.cl7>=10))}
rep(F); print("pullback"); rep(F,"pb")
