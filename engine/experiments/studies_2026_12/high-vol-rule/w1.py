from uni import *; from an import cool
W="/home/user/willmtl/midas6/"; ser=lambda p,c:pd.read_csv(W+p,index_col=0,parse_dates=True)[c]
wh=ser("engine/reports/wheel_final_equity.csv",pd.read_csv(W+"engine/reports/wheel_final_equity.csv",index_col=0).columns[0]); stk=pd.read_csv(W+"backend/_stack_equity.csv",index_col=0,parse_dates=True); print("cols",list(stk.columns)[:3],wh.index[0],wh.index[-1])
# top 100 S&P members by the prior year's average dollar volume (stand-in for the live list)
dv={}
for f in glob.glob("px/*.pkl")+glob.glob("px5/*.pkl"):
    t=os.path.basename(f)[:-4]
    if t in iv: b=pd.read_pickle(f); dv[t]=(b.raw*b.v).groupby(b.index.year).mean()
dv=pd.DataFrame(dv); top={y+1:set(dv.loc[y].dropna().nlargest(100).index) for y in dv.index}
live=np.array([t in top.get(y,()) for t,y in zip(X.t,X.d.dt.year)])&X.mem.values; P=X[r4&live].copy()
print("live-like signals",len(P),"filled",P.pb.notna().sum())
F={"all":P.vol>0,"1y vol <40%":P.vol<.4,"40-60%":P.vol.between(.4,.6),"60%+":P.vol>=.6,"panic week (10+)":P.cl7>=10,"not panic":P.cl7<10,"panic 25+":P.cl7>=25,"volume>=1.3x":P.vr>=1.3}
for n,m in F.items():
    o=f"{n:18}"
    for q in(P.d<"2021",P.d>="2021"):
        g=cool(P[m&q&P.pb.notna()]); mm=g.groupby("m").pb.mean() if "m" in g else g.groupby(g.d.dt.to_period("M")).pb.mean()
        o+=f" | n {len(g):3} mean {100*g.pb.mean():+5.1f} win {100*(g.pb>0).mean():3.0f} bad {100*(g.pb<=-.1).mean():3.0f} sd {100*g.pb.std():4.1f} mo {len(mm)}"
    print(o)
vix=rd("^VIX").c.reindex(CAL).ffill().values; iw=rd("IWM").reindex(CAL); iwo,iwc=iw.o.values,iw.c.values
def side(E,tp,H,sz,mx,perday=99,vixs=0,hedge=0,filt=None,cost=.0025):
    """daily P&L per unit of account equity, excess of T-bills; slot = sz of equity"""
    pos={}; x=np.zeros(N); inv=np.zeros(N)
    for i in range(1,N):
        new=0;r=0
        for t in list(pos):
            sh,e,i0,p0=pos[t]; o,h,c=(q[i] for q in PX[t]); xp=max(e*(1+tp),o) if h>=e*(1+tp) else c if i-i0>=H-1 else None
            r+=sh*((xp*(1-cost) if xp else c)-p0)-sh*p0*RF[i]-hedge*sh*p0*(iwc[i]/iwc[i-1]-1-RF[i])
            if xp: del pos[t]
            else: pos[t][3]=c
        for rs,t in sorted(set(E.get(i,[]))):
            if t in pos or len(pos)>=mx or new>=perday: continue
            o,h,c=(q[i] for q in PX[t]); 
            if not o>0: continue
            s=sz*(min(1,20/vix[i-1]) if vixs else 1)/o; new+=1; xp=max(o*(1+tp),o) if h>=o*(1+tp) else None
            r+=s*((xp*(1-cost) if xp else c)-o*(1+cost))-hedge*s*o*(iwc[i]/iwo[i]-1)
            if not xp: pos[t]=[s,o,i,c]
        x[i]=r; inv[i]=sum(a[0]*a[3] for a in pos.values())
    return x,inv
def mk(m,pb): SIG["w"]=(X[m],pb); return entries("w")
v13=X.vr>=1.3
S={"panic all lists K20 hedged":side(mk(cr&(X.cl7>=10)&v13,0),.1,63,.05,20,2,1,1),"panic members K20 hedged":side(mk(cr&(X.cl7>=10)&v13&X.mem,0),.1,63,.05,20,2,1,1),
"panic members K20 unhedged":side(mk(cr&(X.cl7>=10)&v13&X.mem,0),.1,63,.05,20,2,1,0),"panic25 members hedged":side(mk(cr&(X.cl7>=25)&v13&X.mem,0),.1,63,.05,20,2,1,1)}
L=pd.Series(live,index=X.index)
for n,m in(("4% live-like",L),("4% live-like vol<60",L&(X.vol<.6)),("4% live-like vol<40",L&(X.vol<.4)),("4% live-like panic only",L&(X.cl7>=10)),("4% live-like non-panic",L&(X.cl7<10))): S[n]=side(mk(r4&m,1),.2,21,.06,5)
cs=pd.read_csv(W+"engine/reports/cluster_sleeve.csv",index_col=0,parse_dates=True).x_hedged_K20.reindex(CAL).fillna(0).values; S["repo cluster book K20 hedged"]=(cs,cs*0)
pd.to_pickle(S,"side.pkl")
def sh(r,rf=0): return (r-rf).mean()/r.std()*252**.5
def st(r): q=np.cumprod(1+r); return f"{100*(q[-1]**(252/len(r))-1):5.1f}/{sh(r):4.2f}/{100*(q/np.maximum.accumulate(np.r_[1,q])[1:]-1).min():5.1f}"
bases={"wheel":wh,"stack":stk.iloc[:,1]}
for bn,b in bases.items():
    b=b.reindex(CAL).dropna(); i=np.array([POS[d] for d in b.index]); r=b.pct_change().fillna(0).values; per=[i<N,CAL[i]<"2024",CAL[i]>="2024"]
    print("\n"+bn,"CAGR/Sharpe/DD all | to 2023 | 2024+:",*[st(r[p]) for p in per],sep="  ")
    for n,(x,inv) in S.items():
        z=r+x[i]; print(f"{n:30}",*[st(z[p]) for p in per],"corr %.2f"%np.corrcoef(r,x[i])[0,1],"alone xs pre/2021+ %.2f %.2f"%(sh(x[(CAL>='2006-06')&(CAL<'2021')]),sh(x[CAL>='2021'])),"maxinv %.2f"%inv[i].max(),sep="  ")
