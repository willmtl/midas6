"""Does the calendar month help the live 4% pullback rule? Trades from the repo's own scan(), long sample 1995+ (today's names) and the
repo's saved point-in-time trades 2017+. Filters chosen on entries to 2012, judged 2013+. 0.1% round trip. usage: swing_month.py <midas6>"""
import sys,glob,os,json,re,types,warnings;warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
R=sys.argv[1];sys.modules.setdefault("yfinance",types.ModuleType("yfinance"));sys.path.insert(0,R+"/backend")
from swing_scanner import scan
q=pd.read_pickle("px/QQQ.pkl").a;gs=pd.read_pickle("px/^GSPC.pkl").a["1984":]
mc=gs.groupby(gs.index.to_period("M")).last();below=(mc<mc.rolling(10).mean()).shift(1)      # known at prior month end
spyM=mc.pct_change()
def trades(t):
    b=pd.read_pickle(f"ohlc/{t}.pkl");n=len(b)
    if n<600: return []
    o,h,c=b.o.values,b.h.values,b.c.values;dv=b.dv.rolling(60).mean().values
    m=b.c.groupby(b.index.to_period("M")).last().pct_change();x=(m-spyM.reindex(m.index)).dropna();out=[];busy=-1
    for d,_,k,*_ in sorted(scan(t,b.c,n-260)):
        s=b.index.get_loc(pd.Timestamp(d))
        j=next((j for j in range(s+1,min(s+11,n)) if c[j]<=.97*c[s]),None)
        if j is None or j+21>=n or j+1<=busy: continue
        e=o[j+1];hit=np.flatnonzero(h[j+1:j+22]>=e*1.2);x_=j+1+hit[0] if hit.size else j+21
        r=(max(1.2,o[x_]/e if x_>j+1 else 1.2)-1 if hit.size else c[x_]/e-1)-.001;busy=x_
        D=b.index[j+1];days=b.index[j+1:j+22].to_period("M");w=days.value_counts(normalize=True)   # months the 21-session window touches (calendar is known ahead)
        own=0.;ny=99
        for p,wt in w.items():
            z=x[(x.index.month==p.month)&(x.index<D.to_period("M")-1)];ny=min(ny,len(z));own+=wt*(z.mean() if len(z) else 0)
        oth=x[x.index<D.to_period("M")-1].mean();out.append((t,k,D,b.index[x_],r,own-oth if ny>=5 else np.nan,dv[j]))
    return out
def tstat(d):   # mean, t clustered by entry month
    g=d.groupby(d.D.dt.to_period("M")).r.agg(["sum","count"]);mu=d.r.mean();u=g["sum"]-mu*g["count"];return mu*100,mu/(np.sqrt((u**2).sum())/len(d)) if len(d)>5 else np.nan
def diff(d,f):
    a,b=d[f],d[~f]
    if min(len(a),len(b))<5: return "n/a"
    e=np.where(f,(d.r-a.r.mean())/len(a),-(d.r-b.r.mean())/len(b));se=np.sqrt((pd.Series(e,d.index).groupby(d.D.dt.to_period("M")).sum()**2).sum())
    return f"kept {len(a):4d} {a.r.mean()*100:+5.2f}% | dropped {len(b):4d} {b.r.mean()*100:+5.2f}% | gap {(a.r.mean()-b.r.mean())*100:+5.2f} t {(a.r.mean()-b.r.mean())/se:+4.1f}"
if __name__=="__main__":
    ST=json.load(open("st.json"));N=[os.path.basename(f)[:-4] for f in glob.glob("ohlc/*.pkl")];N=[t for t in N if t not in("QQQ","SPY")]
    with ProcessPoolExecutor(4) as p: T=pd.DataFrame([r for l in p.map(trades,N,chunksize=8) for r in l],columns="t k D X r own dv".split())
    T=T[(T.D>="1995")&(T.dv>=2e7)].sort_values("D").reset_index(drop=True);T["st"]=T.t.isin(ST)
    P=pd.read_csv(R+"/engine/reports/swing_borrow_split_rows.csv",parse_dates=["d_in","d_out"]);print("PIT rows by entry type",P.entry.value_counts().to_dict())
    P=P[P.entry=="pullback10"].rename(columns=dict(d_in="D"))[["t","D","r"]].reset_index(drop=True)
    for d in(T,P): d["mo"]=d.D.dt.month;d["below"]=below.reindex(d.D.dt.to_period("M")).fillna(False).astype(bool).values
    A,B=T[T.D<"2013"],T[T.D>="2013"]
    print("months, mean trade % (n)  <=2012 | 2013+ | PIT 2017+")
    mA,mB,mP=[d.groupby("mo").r.agg(["mean","count"]) for d in(A,B,P)]
    for i in range(1,13): print(f"  {i:2d}  "+" | ".join(f"{m['mean'].get(i,np.nan)*100:+6.2f} ({int(m['count'].get(i,0)):3d})" for m in(mA,mB,mP)))
    j=pd.concat([mA["mean"],mB["mean"],mP["mean"]],axis=1).corr();print("corr of month means  A-B %.2f  A-PIT %.2f"%(j.iloc[0,1],j.iloc[0,2]))
    wm=list(mA["mean"].sort_values().index[:3]);print("worst 3 entry months to 2012:",wm)
    F={"skip Sep":lambda d:d.mo!=9,"skip Feb/Jun/Sep":lambda d:~d.mo.isin([2,6,9]),"skip Feb/Jun/Sep if S&P below 10mo avg":lambda d:~(d.mo.isin([2,6,9])&d.below),
       f"skip worst 3 of <=2012 {wm}":lambda d:~d.mo.isin(wm),"Nov-Apr only":lambda d:d.mo.isin([11,12,1,2,3,4]),"stock's own months above its average":lambda d:d.own>0}
    for nm,d in(("<=2012",A),("2013+",B),("PIT 2017+",P)):
        print(f"\n{nm}: all n {len(d)} mean %.2f%% t %.1f"%tstat(d))
        for k,f in F.items():
            if "own" in k:
                if "own" not in d: continue
                d_=d[d.own.notna()]
            else: d_=d
            print(f"  {k:42s}",diff(d_,f(d_)))
    # portfolio: 5 slots of 20% of the sleeve, first come first served, idle cash 0, daily marks via straight line between entry and exit
    def book(d,f=None,half=False):
        days=pd.bdate_range("1995","2026-12-28");pnl=np.zeros(len(days));slots=[]
        for i,(D,X,r,ok) in enumerate(zip(d.D,d.X,d.r,(f if f is not None else np.ones(len(d),bool)))):
            if not ok and not half: continue
            slots=[s for s in slots if s>D]
            if len(slots)>=5: continue
            slots.append(X);a,b=days.searchsorted(D),days.searchsorted(X);w=.1 if (half and not ok) else .2
            b_=C[d.t.iloc[i]];path=b_[D:X];lr=np.r_[path.iloc[0]/O[d.t.iloc[i]][D]-1,path.pct_change().values[1:]]
            lr[-1]=(1+r)/np.prod(1+lr[:-1])-1;pnl[days.get_indexer(path.index,method="ffill")]+=w*lr
        return pd.Series(pnl,days)
    C={t:pd.read_pickle(f"ohlc/{t}.pkl").c for t in T.t.unique()};O={t:pd.read_pickle(f"ohlc/{t}.pkl").o for t in T.t.unique()}
    def st(s): e=(1+s).cumprod();return "%5.1f%% / %.2f / %5.1f%%"%((e.iloc[-1]**(252/len(s)*len(s)/len(s))-1)*100 if 0 else (e.iloc[-1]**(261/len(s))-1)*100,s.mean()/s.std()*261**.5,(e/e.cummax()-1).min()*100)
    print("\nsleeve alone (100% in 5 slots), CAGR / Sharpe / worst drop:  <=2012 | 2013+")
    for k,f in {"all trades":lambda d:np.ones(len(d),bool),**F}.items():
        s=book(T,np.asarray(f(T)));print(f"  {k:42s}",st(s[:"2012"]),"|",st(s["2013":]))
    # luck: skip any 3 entry months, 2013+
    import itertools;al=np.array([B[~B.mo.isin(c)].r.mean() for c in itertools.combinations(range(1,13),3)])*100
    print("220 sets of 3 skipped months, 2013+ mean trade: median %.2f, best %.2f; Feb/Jun/Sep percentile %.0f, picked percentile %.0f"%(np.median(al),al.max(),*[(al<B[~B.mo.isin(c)].r.mean()*100).mean()*100 for c in([2,6,9],wm)]))

    print("\nhalf size instead of skipping, 2013+ sleeve")
    for k in ("skip Feb/Jun/Sep","Nov-Apr only"): x=book(T,np.asarray(F[k](T)),half=True);print(f"  {k:42s}",st(x[:"2012"]),"|",st(x["2013":]))
    crash=pd.PeriodIndex(["2020-03","2020-04","2025-04"],freq="M");Z=B[~B.D.dt.to_period("M").isin(crash)]
    print("Nov-Apr, 2013+, without Mar/Apr 2020 and Apr 2025:",diff(Z,Z.mo.isin([11,12,1,2,3,4])),"| share of trades in those 3 months %.0f%%"%(100-100*len(Z)/len(B)))
