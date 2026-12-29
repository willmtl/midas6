"""Calendar-month rules on the Nasdaq. Months ranked on 1971-2005 ^IXIC, judged on QQQ 2006-2026. 5 bp per switch, T-bill cash."""
import itertools,numpy as np,pandas as pd
g=lambda t:pd.read_pickle(f"px/{t}.pkl").a
def m(s): return s.groupby(s.index.to_period("M")).last()
irx=m(g("^IRX"))/1200
def prep(t):
    s=g(t);c=m(s);pen=s.shift(1).groupby(s.index.to_period("M")).last();r=c.pct_change()
    below=(pen<((c.rolling(10).sum()-c+pen)/10)).shift(1).where(c.rolling(10).mean().shift(1).notna())   # day-before close decides
    d=pd.DataFrame(dict(r=r,below=below,rf=irx.shift(1).reindex(c.index).ffill())).dropna();d.below=d.below.astype(bool);d["mo"]=d.index.month;return d[d.index<"2026-12"]
def st(r,rf):
    eq=(1+r).cumprod();x=r-rf;return (eq.iloc[-1]**(12/len(r))-1)*100,x.mean()/x.std()*12**.5,(eq/eq.cummax().clip(lower=1)-1).min()*100
def app(d,w): # w weight in index; >1 borrows at rf+1%
    w=pd.Series(w,d.index).astype(float);return w*d.r+(1-w)*d.rf-(w-1).clip(lower=0)*.01/12-w.diff().abs().fillna(0)*.0005
I=prep("^IXIC");A=I[:"2005"];Q=prep("QQQ");T=Q["2006":]
rk=A.groupby("mo").r.agg(["mean","count"]);bl=A[A.below].groupby("mo").r.agg(["mean","count"]);print("IXIC<=2005 month means",(rk["mean"]*100).round(1).to_dict());print("below-MA means",(bl["mean"]*100).round(1).to_dict())
worst=list(rk["mean"].sort_values().index);wb=list(bl["mean"].sort_values().index);best=worst[::-1]
V={"hold":lambda d:np.ones(len(d)),"trend: cash if below MA":lambda d:~d.below,"skip Feb/Jun/Sep if below MA (repo rule)":lambda d:~(d.below&d.mo.isin([2,6,9]))}
for k in(1,2,3,4): V[f"skip worst {k} months {worst[:k]}"]=lambda d,k=k:~d.mo.isin(worst[:k])
for k in(1,2,3,4,5,6): V[f"skip worst {k} below-MA months {wb[:k]}"]=lambda d,k=k:~(d.below&d.mo.isin(wb[:k]))
for k in(3,4,6): V[f"only best {k} months {best[:k]}"]=lambda d,k=k:d.mo.isin(best[:k])
V["1.5x best 4, 1x rest"]=lambda d:np.where(d.mo.isin(best[:4]),1.5,1)
V["1.5x best 4 if above MA, 0 worst 3 if below"]=lambda d:np.where(d.below&d.mo.isin(wb[:3]),0,np.where(~d.below&d.mo.isin(best[:4]),1.5,1))
for n,f in V.items():
    o=[np.round(st(app(d,f(d)),d.rf),2) for d in(A,T,T[:"2015"],T["2016":])]
    print(f"{n:62s}",*[f"{a:6.1f} {b:5.2f} {c:6.1f} |" for a,b,c in o])
# luck check on the held-back years: skip any 3 months when below MA
al=[];b0=st(T.r,T.rf)
for c in itertools.combinations(range(1,13),3): al.append((c,*st(app(T,~(T.below&T.mo.isin(c))),T.rf)))
al=pd.DataFrame(al,columns="set cagr sh dd".split());print("220 sets OOS median cagr/sh",al.cagr.median().round(2),al.sh.median().round(2),"hold",np.round(b0,2))
for c in((2,6,9),tuple(sorted(wb[:3]))): x=al[al.set==c].iloc[0];print(c,"pct rank sharpe",(al.sh<x.sh).mean().round(2),"cagr",(al.cagr<x.cagr).mean().round(2))
for nm,k in(("repo",[2,6,9]),("picked",wb[:3])):
    s=T[T.below&T.mo.isin(k)];print(nm,"skipped months",[(str(i),round(v*100,1)) for i,v in s.r.items()])
    d=app(T,~(T.below&T.mo.isin(k)))-T.r;rng=np.random.default_rng(0);x=d.values;n=len(x);bs=[np.mean(np.concatenate([x[(i+np.arange(12))%n] for i in rng.integers(0,n,n//12+1)])[:n]) for _ in range(4000)];print("  mean excess/yr %.2f, bootstrap 5-95%%: %.2f to %.2f, P(<=0) %.2f"%(x.mean()*1200,*np.percentile(bs,[5,95])*np.array(1200),np.mean(np.array(bs)<=0)))
