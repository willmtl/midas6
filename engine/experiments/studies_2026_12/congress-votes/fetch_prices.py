import sys,json,time,urllib.request;from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/data/studies/congress-votes')
from law_stock_map import rows
import pandas as pd
tk=sorted({t for r in rows for t in r[2]}|{r[3] for r in rows if r[3]}|{'BIL','SPY','XLE','XLV','XLF','XLK','XLI','IYT','ITA','XHB','MOO','XLU','XLB','EEM','IWM','XBI'})
def f(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1325376000&period2=1798502400&interval=1d&events=div,splits"
    for a in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))['chart']['result'][0]
            s=pd.Series(r['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert('America/New_York').strftime('%Y-%m-%d')).dropna()
            return t,s[~s.index.duplicated(keep='last')],r['meta'].get('longName')
        except Exception as e: err=str(e);time.sleep(1.5)
    return t,None,err
with ThreadPoolExecutor(12) as p: R=list(p.map(f,tk))
print('FAIL',[(t,n) for t,s,n in R if s is None])
print('late/short',[(t,s.index[0],s.index[-1],n) for t,s,n in R if s is not None and (s.index[-1]<'2026-12-20')])
pd.DataFrame({t:s for t,s,n in R if s is not None}).sort_index().to_csv('/home/user/px/big2.csv')
json.dump({t:n for t,s,n in R},open('/home/user/px/names.json','w'))
