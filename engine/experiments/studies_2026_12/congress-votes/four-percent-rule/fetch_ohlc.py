import sys,json,time,urllib.request,pickle
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/data/studies/congress-votes')
from law_stock_map import rows
import pandas as pd
ST="AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ".split()
EX="ISRG INTU NOW PANW SCHW BLK SPGI PM MO LIN ACN DHR BKNG UBER PYPL SQ SHOP SNOW PLTR COIN MSTR SMCI MRVL ADI LRCX AMAT KLAC MU CRWD ZM ROKU DOCU TWLO NEM FCX DVN SLB HAL OXY COP EOG MPC VLO PSX WDAY REGN VRTX BIIB ILMN CELG FDX DAL UAL AAL LUV CCL RCL NCLH MGM WYNN LVS EBAY EA ATVI DE EMR ETN CHTR TMUS EL DG DLTR ROST TJX LULU CMG YUM MAR KHC MDLZ CL SO DUK NEE D EXC WBA MCK CI ELV HUM CNC MRNA HOOD ARM DELL HPQ WDC STX GEV VST CEG APP ANET SNPS CDNS ADP FIS".split()
tk=sorted({t for r in rows for t in r[2]}|set(ST)|set(EX)|{'SPY','QQQ'})
def f(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1293840000&period2=1798502400&interval=1d&events=div,splits"
    for a in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))['chart']['result'][0]
            q=r['indicators']['quote'][0];d=pd.DataFrame({'o':q['open'],'h':q['high'],'c':q['close'],'v':q['volume'],'a':r['indicators']['adjclose'][0]['adjclose']},index=pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize()).dropna()
            k=d.a/d.c;d['dv']=d.c*d.v;d['o']*=k;d['h']*=k;d['c']=d.a
            return t,d[~d.index.duplicated(keep='last')][['o','h','c','dv']]
        except Exception as e: time.sleep(1.5)
    return t,None
with ThreadPoolExecutor(12) as p: R=dict(p.map(f,tk))
print(len(R),'fail',[t for t in R if R[t] is None or len(R[t])<300]);pickle.dump({t:d for t,d in R.items() if d is not None and len(d)>=300},open('o.pkl','wb'))
