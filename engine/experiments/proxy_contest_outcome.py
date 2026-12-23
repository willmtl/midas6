# Contested director elections resolved: activist wins seats vs company sweeps. Events from EDGAR full-text search
# (8-K and DFAN14A, 2017+) mentioning a contest and a vote result; outcome read from the text by regex (win = dissident
# nominee(s) elected; loss = all company nominees elected / activist concedes); ambiguous or both = dropped. One event per
# ticker per 180 days (first result filing). Reaction = close before filing -> close of filing day; trade = next open ->
# +5/+21 sessions, minus the median of same-ticker, same-sign, similar-size (0.75-1.33x) days of the prior 2 years
# ("same-size gaps"). Options only if a side holds IS (<=2023) and OOS (2024+) without its top events.
# Output: engine/reports/proxy_contest_outcome.txt, rows engine/reports/proxy_contest_outcome_rows.csv
import html, json, re, time, urllib.parse, urllib.request
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.auditor_scan import UA
def get(url):   # same as asr_initial_delivery.get (that module runs on import)
    time.sleep(0.12)   # SEC fair access: < 10 requests/s
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception as e:
            if k == 5 or getattr(e, 'code', 500) < 500: raise
            time.sleep(3 ** k)
QS = (('"preliminary voting results" "nominees"', '8-K'), ('"proxy contest" "elected"', '8-K'), ('"dissident" "elected"', '8-K'),
      ('"universal proxy card" "elected"', '8-K'), ('"preliminary results" "nominees"', 'DFAN14A'), ('"elected to the board"', 'DFAN14A'))
def hits(q, f, y):
    def build():
        out, k = [], 0
        while True:
            h = json.loads(get('https://efts.sec.gov/LATEST/search-index?' + urllib.parse.urlencode(dict(
                q=q, forms=f, dateRange='custom', startdt=f'{y}-01-01', enddt=f'{y}-12-31', **{'from': k}))))['hits']
            out += [dict(id=x['_id'], cik=x['_source']['ciks'][-1], name=x['_source']['display_names'][-1],
                         filed=x['_source']['file_date'], form=f) for x in h['hits']]
            k += 100
            if k >= min(h['total']['value'], 10000) or not h['hits']:
                return pd.DataFrame(out, columns=['id', 'cik', 'name', 'filed', 'form'])
    return D._cached(f"edgar/efts_proxy/{re.sub(r'[^a-z0-9]+', '_', (q + f).lower()).strip('_')}/{y}", build, final=y < 2026)
def text(id_, cik):
    adsh, fn = id_.split(':')
    def build():
        t = get(f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{adsh.replace("-", "")}/{fn}').decode('latin-1')
        return pd.DataFrame({'t': [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))[:200000]]})
    return D._cached(f'edgar/proxy_doc/{adsh}_{fn}', build).t.iloc[0]
CONTEST = re.compile(r'dissident|proxy contest|proxy fight|universal proxy|consent solicitation|nominated by|nominees of', re.I)
WIN = re.compile(r"(?:nominees?|candidates?|director)s? (?:of|nominated by|proposed by|put forward by|from) (?!the company|the board|our board|its board)[^.]{3,80}(?:was|were|has been|have been) elected"
                 r"|(?:shareholders|stockholders) (?:have )?elected [^.]{0,80}(?:of|from) (?!the company|the board|our board)[^.]{0,40}(?:slate|nominees)"
                 r"|(?:won|secured|gained|winning) (?:\w+ ){0,2}(?:board )?seats?", re.I)
LOSS = re.compile(r"(?:all|each) (?:\w+ ){0,2}of (?:the company.s|our|its|the board.s|the board of directors.) (?:\w+ ){0,3}nominees[^.]{0,80}(?:were|have been|was|are) (?:re-?)?elected"
                  r"|re-?elect(?:ed)? all (?:\w+ ){0,3}of (?:the company.s|our|its|the board.s) (?:\w+ ){0,3}nominees"
                  r"|(?:none|neither) of (?:the )?[^.]{0,60}nominees (?:was|were) elected", re.I)
Y = range(2017, 2027)
def hits_or_skip(q, f, y):   # efts sometimes answers 500 for a whole query-year: skipped, logged, not cached
    try: return hits(q, f, y)
    except Exception as e: print('efts skip', q, f, y, e, flush=True); SKIP.append(f'{f} {q} {y}')
SKIP = []
H = pd.concat([hits_or_skip(q, f, y) for q, f in QS for y in Y]).drop_duplicates('id')
H['ticker'] = H.name.str.extract(r'\(([A-Z]{1,5})[,)]')[0]
H = H.dropna(subset=['ticker']).assign(filed=lambda x: pd.to_datetime(x.filed)).sort_values('filed')
print('docs with a ticker', len(H), flush=True)
cl = []
for r in H.itertuples():
    try: t = text(r.id, r.cik)
    except Exception as e: print('doc skip', r.id, e, flush=True); cl.append(None); continue
    if not CONTEST.search(t): cl.append(None); continue
    w, l = bool(WIN.search(t)), bool(LOSS.search(t))
    cl.append('win' if w and not l else 'loss' if l and not w else None)
H['out'] = cl
E = H.dropna(subset=['out'])
keep, last = [], {}
for tk, d in zip(E.ticker, E.filed):
    ok = tk not in last or (d - last[tk]).days > 180; keep.append(ok); last[tk] = d if ok else last[tk]
E = E[keep].copy()
print('classified events', len(E), E.out.value_counts().to_dict(), flush=True)
spy = D.bars('SPY', '2016-01-01').adj_close
rows = []
for r in E.itertuples():
    try: b = D.bars(r.ticker, '2015-01-01')
    except Exception: continue
    if b is None or len(b) < 300: continue
    c = b.adj_close; o = b.open * c / b.close
    i = c.index.searchsorted(r.filed)
    if i < 260 or i + 22 >= len(c): continue
    x = c / c.shift(1) - 1 - (spy / spy.shift(1) - 1).reindex(c.index)     # daily excess
    ann = x.iloc[i]
    fw = {n: (c.shift(-n) / o - 1 - (spy.shift(-n) / spy - 1).reindex(c.index)).shift(-1) for n in (5, 21)}   # next open -> +n
    hist = x.iloc[i - 504:i - 1]
    m = hist[(np.sign(hist) == np.sign(ann)) & (hist.abs() >= abs(ann) * .75) & (hist.abs() <= abs(ann) * 1.33)].index
    rows.append(dict(t=r.ticker, filed=r.filed, out=r.out, form=r.form, ann=ann, n_ctl=len(m),
                     **{f'x{n}': fw[n].iloc[i] for n in fw}, **{f'c{n}': fw[n].reindex(m).median() for n in fw}))
R = pd.DataFrame(rows); R['oos'] = R.filed >= '2024-01-01'
for n in (5, 21): R[f'd{n}'] = R[f'x{n}'] - R[f'c{n}']
R.to_csv('engine/reports/proxy_contest_outcome_rows.csv', index=False)
def line(v):
    v = v.dropna(); top = v.abs().nlargest(max(1, len(v) // 20)).index
    return f'n {len(v):3d} median {v.median():+.2%} mean {v.mean():+.2%} win {(v > 0).mean():.0%} mean ex-top5%|abs| {v.drop(top).mean():+.2%}'
out = [f'result docs {len(H)}, classified {H.out.notna().sum()}, events after 180-day dedupe {len(E)}, with bars {len(R)}',
       'skipped efts query-years (HTTP 500, docs unknown): ' + ('; '.join(SKIP) or 'none'),
       'events by year: ' + ', '.join(f'{y} {n}' for y, n in R.filed.dt.year.value_counts().sort_index().items()),
       'ann = filing-day excess over SPY; x = next open -> +n excess; d = x minus same-size same-sign same-ticker days']
for c in ('ann', 'x5', 'd5', 'x21', 'd21'):
    out.append(f'\n== {c}')
    for (o, oo), g in R.groupby(['out', 'oos']):
        out.append(f'  {o:4s} {"OOS" if oo else "IS "} {line(g[c])}')
print('\n'.join(out))
open('engine/reports/proxy_contest_outcome.txt', 'w').write('\n'.join(out) + '\n')
