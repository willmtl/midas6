"""Adjusted daily open/high/low/close (Yahoo) for tickers that ever hit P/E z <= -1.5, for realistic limit-order exits. Write-once in engine/.cache/pe_z/ohlc.
  python -I engine/experiments/pe_z_ohlc_fetch.py engine/.cache/pe_z"""
import concurrent.futures as cf, json, os, sys, time, urllib.parse, urllib.request
from collections import Counter
import pandas as pd
P = sys.argv[1]; pk = pd.read_pickle(f'{P}/z_panel.pkl'); tk = list(pk['Z'].columns[((pk['Z'] <= -1.5) & pk['M']).any()])


def one(t):
    f = f'{P}/ohlc/{t}.json'
    if os.path.exists(f): return 'have'
    for a in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=1293840000&period2=1798243200&interval=1d', headers={'User-Agent': 'Mozilla/5.0'}), timeout=40))['chart']['result'][0]
            q = r['indicators']['quote'][0]; json.dump({'t': r['timestamp'], 'a': r['indicators']['adjclose'][0]['adjclose'], **{k[0]: q[k] for k in ('open', 'high', 'low', 'close', 'volume')}}, open(f + '.tmp', 'w')); os.replace(f + '.tmp', f); return 'ok'
        except Exception as e: err = type(e).__name__; time.sleep(2 * (a + 1))
    return 'fail ' + err


print(len(tk)); 
with cf.ThreadPoolExecutor(8) as e: print(Counter(e.map(one, tk)))
