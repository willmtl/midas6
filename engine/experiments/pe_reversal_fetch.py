"""Daily adjusted closes 2011+ (Yahoo) for the tickers in pe_zscore.py, write-once in engine/.cache/pe_z/d1.
  python -I engine/experiments/pe_reversal_fetch.py engine/.cache/pe_z"""
import concurrent.futures as cf, glob, json, os, sys, time, urllib.parse, urllib.request
from collections import Counter
P = sys.argv[1]


def one(t):
    f = f'{P}/d1/{t}.json'
    if os.path.exists(f): return 'have'
    for a in range(4):
        try:
            u = f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=1293840000&period2=1798243200&interval=1d'
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40))['chart']['result'][0]
            json.dump({'t': r['timestamp'], 'a': r['indicators']['adjclose'][0]['adjclose']}, open(f + '.tmp', 'w')); os.replace(f + '.tmp', f); return 'ok'
        except Exception as e: err = type(e).__name__; time.sleep(2 * (a + 1))
    return 'fail ' + err


tk = [os.path.basename(f)[:-5] for f in glob.glob(f'{P}/px/*.json')] + ['SPY']
with cf.ThreadPoolExecutor(8) as e: print(Counter(e.map(one, tk)))
