import engine.data as D, urllib.request
for s in ['GDPNOW','RECPROUSM156N','SAHMREALTIME','DRTSCILM','WRESBAL','WLCFLPCL','THREEFYTP10','DEXJPUS','DEXUSEU','XTEXVA01KRM667S']:
    try: f=D.fred(s); print(s, len(f), f.index[0] if hasattr(f,'index') else '', str(f.iloc[-1])[:60])
    except Exception as e: print(s,'ERR',e)
for u in ['https://www.newyorkfed.org/medialibrary/media/research/data_indicators/ACMTermPremium.xls',
          'https://www.atlantafed.org/-/media/documents/cqer/researchcq/gdpnow/GDPTrackingModelDataAndForecasts.xlsx']:
    try: b=D._get(u); print(u[-40:], len(b))
    except Exception as e: print(u[-40:], 'ERR', e)
try:
    r=D._eodhd('economic-events', **{'from':'2024-01-01','to':'2024-01-31','country':'US','limit':5}); print('econ', str(r)[:400])
except Exception as e: print('econ ERR', e)
for t in ['BDRY','WOOD','UNG','XLU','ITB','EWJ','EEM','XRT','HSY','SBUX','CALM']:
    try: b=D.bars(t, '2019-01-01'); print(t, len(b), b.index[0])
    except Exception as e: print(t, 'ERR', e)
