# BGeometrics free API: 10 requests/hour. Try a full-history param first, then fetch every endpoint, waiting out 429s.
import json, time, urllib.request, os
def get(u):
    while True:
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'research-client'}), timeout=120); return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429: print(time.strftime('%H:%M'), '429, sleep 10m', flush=True); time.sleep(600); continue
            print('HTTP', e.code, u, flush=True); return None
probe = get('https://bitcoin-data.com/v1/sth-sopr?startday=2011-01-01')
full = bool(probe) and probe[0]['d'] < '2020-01-01'
print('full history param works:', full, probe[0]['d'] if probe else None, flush=True)
q = '?startday=2011-01-01' if full else ''
eps = ['supply-profit', 'lth-supply', 'sth-supply', 'lth-mvrv', 'nvts', 'rhodl-ratio', 'binary-cdd']
if full: eps = ['sth-sopr', 'lth-sopr', 'sopr', 'cdd', 'vdd-multiple', 'sth-realized-price', 'lth-realized-price', 'sth-mvrv'] + eps
for e in eps:
    d = get(f'https://bitcoin-data.com/v1/{e}{q}')
    if d: json.dump(d, open(f'bg_{e}.json', 'w')); print(time.strftime('%H:%M'), e, len(d), d[0].get('d'), flush=True)
    time.sleep(370)
print('done', flush=True)
