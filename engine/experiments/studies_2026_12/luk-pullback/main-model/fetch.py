"""Free inputs for the main-model rebuild: Yahoo daily bars for names outside the S&P set, FRED bills and VIX series."""
import yfinance as yf, pandas as pd, urllib.request, io
L=[]
for t,y in {**{x:x for x in "JD PDD SPOT W XPEV BABA BIDU NIO TSM SHOP SE BIIB".split()},"FI":"FI","FISV_old":"FISV","FB_old":"META","CHK":"EXE","RAD":"RAD","AGN":"AGN","BTC-USD":"BTC-USD","QQQ":"QQQ","SPY":"SPY"}.items():
    try:
        d=yf.download(y,start="2015-01-01",progress=False,auto_adjust=False,multi_level_index=False)
        if len(d)<100: print("none",t); continue
        d=d.rename(columns=str.lower).reset_index(); d.columns=[c.lower() for c in d.columns]; d["ticker"]=t; L.append(d[["date","ticker","open","high","low","close","volume"]]); print(t,len(d),d.date.iloc[-1].date())
    except Exception as e: print("fail",t,type(e).__name__)
pd.concat(L).to_parquet("extra.parquet")
for s in ("DTB3","VIXCLS","VXVCLS"):
    b=urllib.request.urlopen(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}",timeout=60).read(); open(s+".csv","wb").write(b); print(s,len(b))
