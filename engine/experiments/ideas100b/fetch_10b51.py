"""Fetch for new idea 78 (2026-12-26): EDGAR full-text search hits for Item 408 Rule 10b5-1 adoption / termination disclosures
in 10-Q / 10-K filings, 2023-04 onward, one query per phrase per calendar month (EFTS caps 10000 hits per query, 100 a page).
Single thread, 0.35 s between requests, SEC UA. Writes engine/.cache/edgar/rule10b51/hits.parquet
(phrase, accession, cik, file_date, form, names); resumable per (phrase, month)."""
import json, os, time, urllib.parse, urllib.request
import pandas as pd
UA = {"User-Agent": "rotation research william2@webisoft.com"}
OUT = 'engine/.cache/edgar/rule10b51'; os.makedirs(OUT, exist_ok=True)
PH = {'adopt': '"adopted a Rule 10b5-1 trading arrangement"', 'term': '"terminated a Rule 10b5-1 trading arrangement"'}
for k, q in PH.items():
    for m in pd.period_range('2023-04', '2026-12', freq='M'):
        fn = f'{OUT}/{k}_{m}.parquet'
        if os.path.exists(fn) and m < pd.Period('2026-12', 'M'): continue
        rows, frm = [], 0
        while True:
            url = "https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode(dict(
                q=q, forms="10-Q,10-K", dateRange="custom", startdt=str(m.start_time.date()), enddt=str(m.end_time.date()), **({"from": frm} if frm else {})))
            for t in range(4):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: j = json.loads(r.read()); break
                except Exception as e:
                    print('retry', k, m, frm, e, flush=True); time.sleep(5 * (t + 1))
            else:
                raise SystemExit('failed')
            time.sleep(.35)
            page = j['hits']['hits']; tot = j['hits']['total']['value']
            for h in page:
                s = h['_source']
                rows.append(dict(phrase=k, accession=h['_id'].split(':')[0], cik=int(s['ciks'][0]) if s.get('ciks') else None,
                                 file_date=s.get('file_date'), form=s.get('form') or s.get('root_form'), names='|'.join(s.get('display_names') or [])))
            frm += len(page)
            if not page or frm >= min(tot, 10000): break
        pd.DataFrame(rows).to_parquet(fn); print(k, m, 'total', tot, 'got', len(rows), flush=True)
fs = sorted(f for f in os.listdir(OUT) if f[:4] in ('adop', 'term') and f.endswith('.parquet'))
H = pd.concat(pd.read_parquet(f'{OUT}/{f}') for f in fs).drop_duplicates(['phrase', 'accession'])
H.to_parquet(f'{OUT}/hits.parquet'); print('hits', len(H), H.groupby('phrase').size().to_dict())
