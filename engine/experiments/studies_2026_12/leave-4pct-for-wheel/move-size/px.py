import sys,json,time,urllib.request,pandas as pd
def get(t):
    for k in range(3):
        try:
            u=f"https://query{1+k%2}.finance.yahoo.com/v8/finance/chart/{t}?period1=1230768000&period2={int(time.time())}&interval=1d"
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
            q=r["indicators"]["quote"][0];a=r["indicators"].get("adjclose",[{"adjclose":q["close"]}])[0]["adjclose"]
            d=pd.DataFrame(dict(o=q["open"],h=q["high"],l=q["low"],c=q["close"],v=q["volume"],a=a),index=pd.to_datetime(r["timestamp"],unit="s").normalize()).astype(float).dropna(subset=["c"])
            return d[~d.index.duplicated(keep="last")]
        except Exception as e:
            err=e
            if "404" in str(e): break
            time.sleep(1+k)
    print(t,"FAIL",str(err)[:80])
if __name__=="__main__":
    for t in sys.argv[1:]:
        d=get(t); 
        if d is not None: d.to_pickle(t.replace("^","")+".pkl"); print(t,len(d),d.index[-1].date(),d.c.iloc[-3:].round(2).tolist())
