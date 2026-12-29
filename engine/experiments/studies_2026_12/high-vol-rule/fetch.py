"""Daily adjusted OHLCV from Yahoo's chart API -> px/<ticker>.pkl"""
import sys, json, time, os, urllib.request, concurrent.futures as cf
import pandas as pd
R="/home/user/willmtl/midas6/engine/experiments/swing_cluster/"
HV=open(R+"hivol_u.py").read().split('U = "')[1].split('"')[0].split()
X="UUUU CCJ UEC DNN NXE URG UROY LEU MP URA URNM REMX QQQ SPY IWM ^VIX XYZ".split()
L=sorted(set(HV+X+sum((open(R+f).read().split() for f in("spx_list.txt","sp400.txt","sp600.txt")),[])))
def get(t):
    f=f"px/{t}.pkl"
    if os.path.exists(f): return t,"cached"
    for k in range(4):
        try:
            u=f"https://query{1+k%2}.finance.yahoo.com/v8/finance/chart/{t.replace('.','-')}?period1=1104537600&period2={int(time.time())}&interval=1d&events=split"
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
            q=r["indicators"]["quote"][0]; a=r["indicators"]["adjclose"][0]["adjclose"]
            d=pd.DataFrame(dict(o=q["open"],h=q["high"],l=q["low"],c=q["close"],v=q["volume"],a=a),index=pd.to_datetime(r["timestamp"],unit="s").normalize()).astype(float).dropna()
            m=d.a/d.c; d["raw"]=d.c
            for x in"ohlc": d[x]*=m
            d=d[~d.index.duplicated(keep="last")]; d.to_pickle(f); return t,len(d)
        except Exception as e:
            err=str(e)[:80]
            if "404" in err or "NoneType" in err or "adjclose" in err: return t,"FAIL "+err
            time.sleep(1+2*k)
    return t,"FAIL "+err
if __name__=="__main__":
    with cf.ThreadPoolExecutor(6) as p: res=list(p.map(get,sys.argv[1:] or L))
    bad=[r for r in res if "FAIL" in str(r[1])]; print(len(res),"tickers;",len(bad),"failed",bad[:60])
