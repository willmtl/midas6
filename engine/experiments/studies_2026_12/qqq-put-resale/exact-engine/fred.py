"""Cache FRED series for the engine: fred.py ENGINE_DATA CSV_DIR"""
import sys, pandas as pd, pathlib
r=pathlib.Path(sys.argv[1])/'fred'; r.mkdir(exist_ok=True)
for s in ('DTB3','DEXCAUS','CPIAUCSL'):
    d=pd.read_csv(f'{sys.argv[2]}/{s}.csv'); d.columns=['date','value']; d['date']=pd.to_datetime(d.date); d['value']=pd.to_numeric(d.value,errors='coerce'); d.to_parquet(r/f'{s}_{pd.Timestamp.now("America/New_York"):%Y%m%d}.parquet'); print(s,len(d),d.date.max())
