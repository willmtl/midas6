import pandas as pd,csv,sys
R="/home/user/fja05680/sp500/"
I=pd.read_csv(R+"S&P 500 Ticker Intervals.csv"); I.columns=["t","name","a","b"][-len(I.columns):] if len(I.columns)==4 else ["t","a","b"]
I["a"]=pd.to_datetime(I.a); I["b"]=pd.to_datetime(I.b).fillna(pd.Timestamp("2027")); I=I[I.b>="2006-06-01"]
if __name__=="__main__":
    import os,fetch,concurrent.futures as cf
    print(len(I),I.t.nunique(),I[I.t.isin(["META","FB","SIVB","LEH"])].to_string())
    T=sorted(t for t in I.t.unique() if not os.path.exists(f"px/{t}.pkl") and not os.path.exists(f"px5/{t}.pkl"))
    os.chdir("px5") if False else None
    n0=set(os.listdir("px"))
    with cf.ThreadPoolExecutor(6) as p: res=list(p.map(fetch.get,T))
    for f in set(os.listdir("px"))-n0: os.rename("px/"+f,"px5/"+f)
    print(len(T),"extra asked; got",sum("FAIL" not in str(r[1]) for r in res))
    cov=[]
    for t,a,b in zip(I.t,I.a,I.b):
        f=next((d+"/"+t+".pkl" for d in("px","px5") if os.path.exists(d+"/"+t+".pkl")),None); lo,hi=max(a,pd.Timestamp("2006-06-01")),min(b,pd.Timestamp("2026-12-24"))
        have=0
        if f: x=pd.read_pickle(f).index; have=((x>=lo)&(x<=hi)).sum()
        cov.append((t,a,b,(hi-lo).days*252/365.25,have))
    c=pd.DataFrame(cov,columns="t a b need have".split()); c["have"]=c[["need","have"]].min(axis=1); c.to_pickle("cov.pkl")
    print("member-days covered",round(c.have.sum()/c.need.sum(),3)); y=c[c.have<.5*c.need]; print("intervals mostly missing",len(y),"of",len(c)); print(" ".join(y.t))
