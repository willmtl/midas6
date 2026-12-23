import json, time, urllib.request, re
from engine.experiments.auditor_scan import UA
get = lambda u: (time.sleep(.3), urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())[1]
s = json.loads(get('https://data.sec.gov/submissions/CIK0000927628.json'))['filings']['recent']
ix = [i for i, f in enumerate(s['form']) if f == '8-K'][:12]
for i in ix: print(s['filingDate'][i], s['acceptanceDateTime'][i], s['items'][i], s['primaryDocument'][i], s['accessionNumber'][i])
i = [i for i in ix if '2.02' not in s['items'][i]][0]; acc = s['accessionNumber'][i].replace('-', '')
idx = json.loads(get(f'https://www.sec.gov/Archives/edgar/data/927628/{acc}/index.json'))
print([x['name'] for x in idx['directory']['item']])
ex = [x['name'] for x in idx['directory']['item'] if '99' in x['name'] and x['name'].endswith('htm')]
if ex:
    t = re.sub(r'<[^>]+>', ' ', get(f'https://www.sec.gov/Archives/edgar/data/927628/{acc}/{ex[0]}').decode('latin1'))
    t = re.sub(r'(&#160;|&nbsp;|\s)+', ' ', t); print(t[:2500])
