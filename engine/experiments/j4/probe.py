import engine.data as D
for s in ('SOFR','IORB','IOER','RETAILIRSA','RETAILIMSA','RSXFS','RSAFS','MRTSIR44X722USS'):
    try: x = D.fred(s); print(s, len(x), x.index.min(), x.index.max(), x.iloc[-1])
    except Exception as e: print(s, 'ERR', e)
for u in ('https://api.stlouisfed.org/fred/series/observations?series_id=RETAILIRSA&file_type=json&realtime_start=1776-07-04&realtime_end=9999-12-31',
          'https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=RETAILIRSA&vintage_date=2021-01-01',
          'https://fred.stlouisfed.org/graph/fredgraph.csv?id=RETAILIRSA&vintage_date=2021-01-01'):
    try: b = D._get(u); print(u[:60], len(b), b[:200])
    except Exception as e: print(u[:60], 'ERR', e)
