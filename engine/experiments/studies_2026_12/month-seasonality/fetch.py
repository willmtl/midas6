"""Daily adjusted close and dollar volume from Yahoo's chart API -> px/<ticker>.pkl. usage: fetch.py <midas6 checkout>"""
import sys,json,time,os,urllib.request,urllib.parse,concurrent.futures as cf
import pandas as pd
R=sys.argv[1]+"/engine/experiments/swing_cluster/"
L=sorted({t.replace(".","-") for f in("spx_list.txt","sp400.txt","sp600.txt") for t in open(R+f).read().split()}|{"QQQ","SPY","^GSPC","^IXIC","^NDX","^IRX","NFLX"})
def get(t):
    f=f"px/{t}.pkl"
    if os.path.exists(f): return t,1
    for k in range(5):
        try:
            u=f"https://query{1+k%2}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=-1500000000&period2={int(time.time())}&interval=1d&events=split"
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=40))["chart"]["result"][0]
            q=r["indicators"]["quote"][0];a=r["indicators"]["adjclose"][0]["adjclose"]
            d=pd.DataFrame(dict(a=a,c=q["close"],v=q["volume"]),index=(pd.to_datetime(r["timestamp"],unit="s")).normalize()).astype(float).dropna(subset=["a"])
            d=d[~d.index.duplicated(keep="last")];d.to_pickle(f);return t,len(d)
        except Exception as e: err=str(e)[:80];time.sleep(1+2*k)
    return t,"FAIL "+err
with cf.ThreadPoolExecutor(8) as p: res=list(p.map(get,L))
bad=[r for r in res if "FAIL" in str(r[1])];print(len(res),"tickers",len(bad),"failed",bad[:40])
