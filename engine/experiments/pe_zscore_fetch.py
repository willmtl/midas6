"""Data for pe_zscore.py: SEC XBRL EPS facts (with filing dates) and Yahoo monthly prices + splits for every S&P 500 member
since 2010 that still has a ticker. Write-once JSON in engine/.cache/pe_z/{eps,px}. SEC asks for <= 10 requests/s.
  python -I engine/experiments/pe_zscore_fetch.py engine/.cache/pe_z"""
import concurrent.futures as cf, csv, json, os, sys, threading, time, urllib.error, urllib.parse, urllib.request

P = sys.argv[1]
cur = {r['Symbol'].replace('.', '-'): r for r in csv.DictReader(open(f'{P}/constituents.csv', encoding='utf-8'))}
cik = {k.replace('.', '-'): int(v) for k, v in json.load(open(f'{P}/ticker_to_cik.json')).items()}
cik |= {k: int(r['CIK']) for k, r in cur.items() if r.get('CIK')}
tk = sorted({r['ticker'].replace('.', '-') for r in csv.DictReader(open(f'{P}/sp500_intervals.csv', encoding='utf-8')) if not r['end_date'] or r['end_date'] >= '2010-01-01'} | set(cur))
lock = threading.Lock(); last = [0.]


def get(url, ua, gap):
    for a in range(4):
        if gap:
            with lock:
                w = last[0] + gap - time.time()
                if w > 0: time.sleep(w)
                last[0] = time.time()
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ua}), timeout=40))
        except urllib.error.HTTPError as e:
            if e.code in (404, 400, 422): return None
            err = e.code
        except Exception as e: err = type(e).__name__
        time.sleep(3 * (a + 1))
    return {'failed': str(err)}


def save(path, o):
    json.dump(o, open(path + '.tmp', 'w')); os.replace(path + '.tmp', path)


def eps(t):
    f = f'{P}/eps/{t}.json'
    if os.path.exists(f) or t not in cik: return 'have' if os.path.exists(f) else 'nocik'
    o = {}
    for tag in ('EarningsPerShareDiluted', 'EarningsPerShareBasicAndDiluted', 'EarningsPerShareBasic'):
        j = get(f'https://data.sec.gov/api/xbrl/companyconcept/CIK{cik[t]:010d}/us-gaap/{tag}.json', 'research-script/1.0', .15)
        if j and 'failed' in j: return 'fail ' + j['failed']
        if j: o[tag] = j['units'].get('USD/shares', [])
        if tag == 'EarningsPerShareDiluted' and len(o.get(tag, [])) > 60: break
    save(f, {'name': t, 'cik': cik[t], 'facts': o}); return 'ok' if o else 'empty'


def px(t):
    f = f'{P}/px/{t}.json'
    if os.path.exists(f): return 'have'
    j = get(f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=1167609600&period2=1798243200&interval=1mo&events=split', 'Mozilla/5.0', 0)
    if j is None: return 'none'
    if 'failed' in j: return 'fail ' + j['failed']
    if not j['chart']['result'] or 'timestamp' not in j['chart']['result'][0]: return 'none'
    save(f, j['chart']['result'][0]); return 'ok'


from collections import Counter
print(len(tk), 'tickers')
with cf.ThreadPoolExecutor(6) as e: a = dict(zip(tk, e.map(px, tk)))
print('prices', Counter(a.values()))
with cf.ThreadPoolExecutor(6) as e: b = dict(zip(tk, e.map(eps, tk)))
print('eps', Counter(b.values())); print('no cik', [k for k, v in b.items() if v == 'nocik'][:60])

# Holding-company reorganisations: the predecessor's filings sit under its old CIK
PREV = {'XOM': [34088], 'GOOGL': [1288776], 'GOOG': [1288776], 'DIS': [1001039], 'CI': [701221], 'MDT': [64670], 'AVGO': [1441634, 1649338], 'APA': [6769], 'ETN': [31277]}
for t, cs in PREV.items():
    f = f'{P}/eps/{t}.prev.json'
    if os.path.exists(f): continue
    r = [get(f'https://data.sec.gov/api/xbrl/companyconcept/CIK{c:010d}/us-gaap/EarningsPerShareDiluted.json', 'research-script/1.0', .15) for c in cs]
    if any(j and 'failed' in j for j in r): print(t, 'failed'); continue
    v = [x for j in r if j for x in j['units'].get('USD/shares', [])]; save(f, v); print(t, 'predecessor facts', len(v), [j['entityName'] for j in r if j])
