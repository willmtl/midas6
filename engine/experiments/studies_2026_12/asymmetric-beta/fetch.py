import re,json,time,sys,urllib.request
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
s=open('/home/user/willmtl/midas6/sector_holdings.py').read()
t={x.replace('.','-') for x in re.findall(r'"([A-Z]{1,5}(?:[.-][AB])?)"',s)}|{'QQQ','SPY','MSFT','^VIX'}
def g(k):
    u=f'https://query1.finance.yahoo.com/v8/finance/chart/{k.replace("^","%5E")}?period1=1230768000&period2=1798500000&interval=1d&events=div%2Csplits'
    for a in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=25))['chart']['result'][0]
            q=r['indicators']['quote'][0]
            d=pd.DataFrame({'c':q['close'],'o':q['open'],'v':q['volume'],'a':r['indicators']['adjclose'][0]['adjclose']},index=pd.to_datetime(r['timestamp'],unit='s').normalize())
            return k,r['meta']['instrumentType'],d[~d.index.duplicated(keep='last')]
        except urllib.error.HTTPError as e:
            if e.code==404: return k,'404',None
            err=e.code; time.sleep(3*(a+1))
        except Exception as e: err=repr(e)[:60]; time.sleep(1)
    return k,f'ERR {err}',None
with ThreadPoolExecutor(10) as ex: R=list(ex.map(g,sorted(t)))
import collections;print(collections.Counter(x[1] for x in R))
pd.to_pickle({k:(i,d) for k,i,d in R if d is not None},'data/px.pkl')
