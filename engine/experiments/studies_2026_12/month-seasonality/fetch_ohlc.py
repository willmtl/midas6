"""Adjusted daily open/high/close for the scanner's fixed list plus today's S&P 500 -> ohlc/<ticker>.pkl. usage: fetch_ohlc.py <midas6 checkout>"""
import sys,json,time,os,re,urllib.request,concurrent.futures as cf,pandas as pd
R=sys.argv[1];src=open(R+"/backend/swing_scanner.py").read();ST="".join(re.findall(r'"([^"]*)"',src.split("ST = (")[1].split(").split")[0])).split()
L=sorted({t.replace(".","-") for t in open(R+"/engine/experiments/swing_cluster/spx_list.txt").read().split()}|set(ST)|{"QQQ","SPY"})
json.dump(ST,open("st.json","w"))
def get(t):
    f=f"ohlc/{t}.pkl"
    if os.path.exists(f): return t,1
    for k in range(5):
        try:
            u=f"https://query{1+k%2}.finance.yahoo.com/v8/finance/chart/{t}?period1=600000000&period2={int(time.time())}&interval=1d&events=split"
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=40))["chart"]["result"][0]
            q=r["indicators"]["quote"][0];a=r["indicators"]["adjclose"][0]["adjclose"]
            d=pd.DataFrame(dict(o=q["open"],h=q["high"],c=q["close"],v=q["volume"],a=a),index=pd.to_datetime(r["timestamp"],unit="s").normalize()).astype(float).dropna()
            d=d[(d.o>0)&(d.c>0)];m=d.a/d.c;d["dv"]=d.c*d.v
            for x in"oh": d[x]*=m
            d["c"]=d.a;d=d[~d.index.duplicated(keep="last")];d.to_pickle(f);return t,len(d)
        except Exception as e: err=str(e)[:80];time.sleep(1+2*k)
    return t,"FAIL "+err
with cf.ThreadPoolExecutor(8) as p: res=list(p.map(get,L))
print(len(ST),len(res),[r for r in res if "FAIL" in str(r[1])])
