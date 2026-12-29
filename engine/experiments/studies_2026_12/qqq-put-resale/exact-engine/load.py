"""Fill the Midas6 engine's cache (ENGINE_DATA) with real QQQ quotes 2011-2025, prices, splits and SEC earnings dates. No engine code is changed.
usage: load.py ENGINE_DATA OPT_DIR SPY_PRICES.parquet"""
import sys, json, time, urllib.request, glob, pathlib, numpy as np, pandas as pd, pyarrow.parquet as pq
from concurrent.futures import ProcessPoolExecutor
ROOT,OPT,SPY=pathlib.Path(sys.argv[1]),sys.argv[2],sys.argv[3]
now=pd.Timestamp.now('America/New_York'); today=f'{now:%Y%m%d}'; yday=str((now-pd.Timedelta(days=1)).date())
def put(df,name): f=ROOT/f'{name}.parquet'; f.parent.mkdir(parents=True,exist_ok=True); df.to_parquet(f)
def year(f):
    y=f[-12:-8]; out=[]
    for b in pq.ParquetFile(f).iter_batches(400000,columns=['date','expiration','strike','type','bid','ask','last','volume']):
        d=b.to_pandas(); d['date']=pd.to_datetime(d.date).astype('datetime64[ns]'); d['expiration']=pd.to_datetime(d.expiration).astype('datetime64[ns]')
        out.append(d[(d.expiration-d.date).dt.days.between(0,60)])
    d=pd.concat(out,ignore_index=True); d['right']=d.type.str[0].str.upper()
    for k in ('strike','bid','ask','last','volume'): d[k]=d[k].astype(float)
    dup=d.duplicated(['date','expiration','strike','right']).sum(); d=d.rename(columns={'last':'close'}).drop_duplicates(['date','expiration','strike','right'])
    put(d[['date','expiration','strike','right','bid','ask','close','volume']],f'chain_eod/QQQ/{y}')
    return y,len(d),d.date.nunique(),int(dup),int(((d.strike*2)%1!=0).sum())
if __name__=='__main__':
    for tk,p in (('QQQ',OPT+'/underlying_prices.parquet'),('SPY',SPY)):
        u=pd.read_parquet(p); u['date']=pd.to_datetime(u.date); u=u.set_index('date').sort_index()['2005':].astype({k:float for k in('open','high','low','close','volume')})
        b=u[['open','high','low','close','volume']].copy()
        for k in ('open','high','low','close'): b['adj_'+k]=b[k]          # no QQQ/SPY split since 2005
        put(b,f'bars/{tk}_2019-01-01_{yday}')
        put(pd.DataFrame(columns=['execution_date','split_from','split_to']),f'splits/{tk}_{today}'); put(pd.DataFrame(columns=['ex_dividend_date','pay_date','cash_amount']),f'dividends/{tk}_{today}')
    put(pd.DataFrame({'date':[],'expiration':[],'strike':[],'right':[],'bid':[],'ask':[],'close':[],'volume':[]}),'chain_eod/SPY/0')
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(year,sorted(glob.glob(OPT+'/options_*.parquet'))): print(*r)
    get=lambda n:(time.sleep(.2),json.load(urllib.request.urlopen(urllib.request.Request('https://data.sec.gov/submissions/'+n,headers={'User-Agent':'research-script/1.0'}),timeout=60)))[1]
    for tk,ck in dict(AAPL=[320193],MSFT=[789019],NVDA=[1045810],AMZN=[1018724],META=[1326801],GOOGL=[1288776,1652044]).items():
        r=[]
        for k in ck:
            j=get(f'CIK{k:010d}.json')
            for p in [j['filings']['recent']]+[get(x['name']) for x in j['filings']['files']]: r+=[a[:10] if a else f for f,i,a,t in zip(p['filingDate'],p['items'],p['acceptanceDateTime'],p['form']) if t=='8-K' and '2.02' in i]
        keep=[]
        for d in sorted(set(r)):
            if not keep or (pd.Timestamp(d)-pd.Timestamp(keep[-1])).days>45: keep.append(d)
        k=[d for d in keep if d>='2011']; put(pd.DataFrame(dict(report_date=keep,when=None,eps_actual=np.nan,eps_estimate=np.nan,surprise_pct=np.nan)),f'earnings/{tk}_eps_{today}')
        print(tk,len(k),'reports since 2011',k[:3],k[-3:],'raw',len([d for d in set(r) if d>='2011']))
