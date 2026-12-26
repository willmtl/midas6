"""Extra SEC XBRL frames for the SEC-fundamentals ideas (2026-12-26): deferred revenue, RPO, stock comp, capex, goodwill
impairment, diluted/basic shares, pretax income. Same layout as ideas100/fetch/sec_frames_dl.sh (raw_frames/{tag}/{period}.json,
404 marker), then converted with ideas100/fetch/sec_convert.py frames(). Single thread, 0.3 s+ sleep, SEC User-Agent.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/sec_fetch_extra.py [frames|subs]
subs: data.sec.gov/submissions/CIK##########.json for the CIKs in engine/.cache/sec_xbrl/subs_ciks.txt (10-Q/10-K filing dates,
idea 67 late filers) -> raw_subs/, converted to filings.parquet."""
import json, os, sys, time, glob
import requests
import pandas as pd

R = 'engine/.cache/sec_xbrl'
UA = {'User-Agent': 'rotation research william2@webisoft.com', 'Accept-Encoding': 'gzip, deflate'}
INST = ['ContractWithCustomerLiabilityCurrent', 'DeferredRevenueCurrent', 'RevenueRemainingPerformanceObligation']
DUR = [('ShareBasedCompensation', 'USD'), ('PaymentsToAcquirePropertyPlantAndEquipment', 'USD'), ('GoodwillImpairmentLoss', 'USD'),
       ('WeightedAverageNumberOfDilutedSharesOutstanding', 'shares'), ('WeightedAverageNumberOfSharesOutstandingBasic', 'shares'),
       ('IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest', 'USD')]
S = requests.Session(); S.headers.update(UA)


def get(url, f):
    if os.path.exists(f) or os.path.exists(f + '.404'):
        return
    for a in range(6):
        try:
            r = S.get(url, timeout=60)
        except Exception as e:
            print('err', e, url, flush=True); time.sleep(5 * (a + 1)); continue
        time.sleep(0.35)
        if r.status_code == 200:
            open(f, 'wb').write(r.content); return
        if r.status_code == 404:
            open(f + '.404', 'w').close(); return
        print('retry', r.status_code, url, flush=True); time.sleep(2 * (a + 1) ** 2)
    print('FAILED', url, flush=True)


def frames():
    for y in range(2009, 2027):
        for q in range(1, 5):
            for t in INST:
                os.makedirs(f'{R}/raw_frames/{t}', exist_ok=True)
                get(f'https://data.sec.gov/api/xbrl/frames/us-gaap/{t}/USD/CY{y}Q{q}I.json', f'{R}/raw_frames/{t}/CY{y}Q{q}I.json')
            for t, u in DUR:
                os.makedirs(f'{R}/raw_frames/{t}', exist_ok=True)
                get(f'https://data.sec.gov/api/xbrl/frames/us-gaap/{t}/{u}/CY{y}Q{q}.json', f'{R}/raw_frames/{t}/CY{y}Q{q}.json')
        for t, u in DUR:
            get(f'https://data.sec.gov/api/xbrl/frames/us-gaap/{t}/{u}/CY{y}.json', f'{R}/raw_frames/{t}/CY{y}.json')
        print('year', y, flush=True)
    print('DONE frames')


def subs():
    os.makedirs(f'{R}/raw_subs', exist_ok=True)
    ciks = [int(x) for x in open(f'{R}/subs_ciks.txt').read().split()]
    for i, c in enumerate(ciks):
        get(f'https://data.sec.gov/submissions/CIK{c:010d}.json', f'{R}/raw_subs/CIK{c:010d}.json')
        if i % 200 == 0:
            print('subs', i, len(ciks), flush=True)
    rows = []
    for f in glob.glob(f'{R}/raw_subs/CIK*.json'):
        if '-submissions-' in f:
            continue
        j = json.load(open(f)); c = int(j['cik'])
        blocks = [j['filings']['recent']]
        for x in j['filings'].get('files', []):            # older filings pages
            g = f'{R}/raw_subs/{x["name"]}'
            get(f'https://data.sec.gov/submissions/{x["name"]}', g)
            if os.path.exists(g):
                blocks.append(json.load(open(g)))
        for b in blocks:
            d = pd.DataFrame({k: b[k] for k in ('accessionNumber', 'filingDate', 'reportDate', 'form')})
            d = d[d.form.isin(['10-Q', '10-K', '10-Q/A', '10-K/A', '10-KT', 'DEF 14A'])]
            d['cik'] = c; rows.append(d)
    df = pd.concat(rows, ignore_index=True)
    df['filingDate'] = pd.to_datetime(df.filingDate); df['reportDate'] = pd.to_datetime(df.reportDate, errors='coerce')
    df.to_parquet(f'{R}/filings.parquet', index=False)
    print('filings', df.shape, df.cik.nunique())


if __name__ == '__main__':
    for a in sys.argv[1:] or ['frames']:
        globals()[a]()
