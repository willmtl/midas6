import numpy as np,pandas as pd
pd.set_option("display.width",220); pd.set_option("display.max_rows",300)
D=pd.read_pickle("days.pkl"); D["era"]=np.where(D.d.dt.year>=2021,"21+","pre"); D["m"]=D.d.dt.to_period("M")
D["db"]=pd.cut(D.dd,[-1,-.8,-.65,-.5,-.35,-.2]).astype(str); D["vb"]=pd.cut(D.vol,[0,.4,.6,.8,1,9]).astype(str)
# baseline: every day of the same vol bucket, depth and era
OUT=["r20","r10","rv","h21","h63","pb"]
for x in OUT: D["x"+x]=D[x]-D.groupby(["era","vb","db"])[x].transform("mean")
def cool(g,k=21):
    keep=[];last={}
    for i,t,a in zip(g.index,g.t,(g.age*252).round().astype(int)):
        if a-last.get(t,-99)>=k: keep.append(i); last[t]=a
    return g.loc[keep]
def st(g,x="r20"):
    g=g[g[x].notna()]
    if len(g)<8: return dict(n=len(g))
    mm=g.groupby("m")["x"+x].mean()
    return dict(n=len(g),mean=100*g[x].mean(),med=100*g[x].median(),win=100*(g[x]>0).mean(),bad=100*(g[x]<=-.15).mean(),ex=100*g["x"+x].mean(),mon=len(mm),t=mm.mean()/mm.std()*len(mm)**.5)
def rep(items,x="r20",B=None):
    r=[]
    for k,m in items.items():
        g=cool(D[m]); a,b=st(g[g.era=="pre"],x),st(g[g.era=="21+"],x)
        r.append({"case":k,**{p+"_pre":v for p,v in a.items()},**{p+"_21":v for p,v in b.items()}})
    print(pd.DataFrame(r).round(1).to_string(index=False))
