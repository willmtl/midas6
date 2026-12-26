import os, urllib.request, json
k=os.environ.get('EODHD_API_KEY')
for s in ('VXN.INDX','VIX.INDX'):
    u=f'https://eodhd.com/api/intraday/{s}?interval=5m&from=1704290400&to=1704326400&fmt=json&api_token={k}'
    try:
        j=json.loads(urllib.request.urlopen(u,timeout=60).read()); print(s, len(j), j[:2] if isinstance(j,list) else j)
    except Exception as e: print(s,'ERR',e)
