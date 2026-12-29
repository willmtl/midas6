import json,time,urllib.request,urllib.error,pandas as pd,numpy as np
from concurrent.futures import ThreadPoolExecutor
I=pd.read_csv('/home/user/work/sp/src/S&P 500 Ticker Intervals.csv',parse_dates=['start_date','end_date']);I['end_date']=I.end_date.fillna(pd.Timestamp('2027-06-01'));I=I[I.end_date>='2006-01-01']
T=sorted({t.replace('.','-') for t in I.ticker.dropna()})+['QQQ','SPY','^IRX']
def g(k):
    u=f'https://query1.finance.yahoo.com/v8/finance/chart/{k.replace("^","%5E")}?period1=1072915200&period2=1798700000&interval=1d'
    for a in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=25))['chart']['result'][0];x=r['indicators']['quote'][0]
            d=pd.DataFrame({'o':x['open'],'h':x['high'],'l':x['low'],'c':x['close'],'v':x['volume'],'a':r['indicators']['adjclose'][0]['adjclose']},index=pd.to_datetime(r['timestamp'],unit='s').normalize()).astype(float)
            d=d[~d.index.duplicated(keep='last')].dropna(subset=['c','a']);f=d.a/d.c
            d['raw']=d.c
            for z in 'ohl':d[z]*=f
            d['c']=d.a;return k,d.drop(columns='a')
        except urllib.error.HTTPError as e:
            if e.code in(400,404):return k,None
            time.sleep(3*(a+1))
        except Exception:time.sleep(1)
    return k,None
with ThreadPoolExecutor(10) as ex:R={k:d for k,d in ex.map(g,T) if d is not None and len(d)>100}
pd.to_pickle(R,'px.pkl');I.to_pickle('iv.pkl');print(len(T),len(R),R['QQQ'].index[[0,-1]])
