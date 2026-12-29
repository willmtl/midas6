import json,time,threading,gzip,urllib.request,urllib.error,collections
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
P=pd.read_pickle('data/px.pkl');eq=[k for k,(i,d) in P.items() if i=='EQUITY' and len(d)>300]
L=threading.Lock();nx=[0.]
def get(u):
    for a in range(4):
        with L:
            w=max(0,nx[0]-time.time());nx[0]=max(nx[0],time.time())+.14
        time.sleep(w)
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'stock-research-script','Accept-Encoding':'gzip'}),timeout=30).read()
            return json.loads(gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b)
        except urllib.error.HTTPError as e:
            err=e.code
            if e.code in(403,404):raise
            time.sleep(3)
    raise RuntimeError(err)
cik={k:int(v) for k,v in json.load(open('dl/map.json')).items()}
def one(k):
    if k not in cik:return k,None
    try:
        r=get(f'https://data.sec.gov/submissions/CIK{cik[k]:010d}.json')  
        if k not in r['tickers']:return k,'ticker mismatch'
        r=r['filings'];parts=[r['recent']]
        parts+=[get('https://data.sec.gov/submissions/'+x['name']) for x in r.get('files',[]) if x['filingTo']>='2009-01-01']
        return k,[p['acceptanceDateTime'][i] for p in parts for i in range(len(p['form'])) if p['form'][i].startswith('8-K') and '2.02' in (p['items'][i] or '')]
    except Exception as e:return k,repr(e)
with ThreadPoolExecutor(8) as ex:R=dict(ex.map(one,eq))
print(collections.Counter('nocik' if v is None else v if isinstance(v,str) else 'empty' if not v else 'ok' for v in R.values()))
print('MSFT',len(R['MSFT']),sorted(R['MSFT'])[-3:])
json.dump({k:v for k,v in R.items() if isinstance(v,list) and v},open('data/earn.json','w'))
