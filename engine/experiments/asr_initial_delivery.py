# Accelerated share repurchases ranked by the initial share delivery as a share of shares outstanding. Events: 8-Ks
# (EDGAR full-text search, 2016-10+) mentioning an accelerated share repurchase with an initial delivery; the share count
# is read from the 8-K / press release text, shares outstanding from XBRL dei:EntityCommonStockSharesOutstanding (last
# cover-page value dated on or before the filing). One event per ticker per 90 days. Entry: open of the session after
# the filing date; excess return over SPY at +5/+21/+63 sessions (split-adjusted). Terciles of initial delivery / shares.
# Options only if the top tercile beats the bottom in IS (filed <= 2023) and OOS (2024+) without its biggest events.
# Output: engine/reports/asr_initial_delivery.txt, rows engine/reports/asr_initial_delivery_rows.csv
import json, re, sys, time, urllib.parse, urllib.request
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.auditor_scan import UA
QS = ('"accelerated share repurchase" "initial delivery"', '"accelerated share repurchase" "initially receive"',
      '"accelerated share repurchase" "initially received"', '"accelerated stock repurchase" "initial delivery"')
def get(url):
    time.sleep(0.12)   # SEC fair access: < 10 requests/s
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception as e:
            if k == 5 or getattr(e, 'code', 500) < 500: raise
            time.sleep(3 ** k)
def hits(q, qt):
    a = pd.Period(qt, 'Q')
    def build():
        out, k = [], 0
        while True:
            h = json.loads(get('https://efts.sec.gov/LATEST/search-index?' + urllib.parse.urlencode(dict(
                q=q, forms='8-K', dateRange='custom', startdt=str(a.start_time.date()), enddt=str(a.end_time.date()), **{'from': k}))))['hits']
            out += [dict(id=x['_id'], cik=x['_source']['ciks'][0], name=x['_source']['display_names'][0],
                         filed=x['_source']['file_date'], ftype=x['_source'].get('file_type', '')) for x in h['hits']]
            k += 100
            if k >= min(h['total']['value'], 10000) or not h['hits']:
                return pd.DataFrame(out, columns=['id', 'cik', 'name', 'filed', 'ftype'])
    return D._cached(f"edgar/efts_asr/{re.sub(r'[^a-z]+', '_', q.lower()).strip('_')}/{qt}", build)
NUM = re.compile(r'(\d[\d,]*(?:\.\d+)?)\s*(million|billion)?\s+(?:shares|of (?:its|the company.s|our) (?:common )?(?:stock|shares))', re.I)
def initial_shares(id_, cik):
    adsh, fn = id_.split(':')
    def build():
        raw = get(f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{adsh.replace("-", "")}/{fn}').decode('utf-8', 'ignore')
        txt = re.sub(r'\s+', ' ', re.sub(r'&nbsp;|&#160;|&#xa0;', ' ', re.sub(r'<[^>]+>', ' ', raw)))
        return pd.DataFrame({'text': [txt[:400000]]})
    txt = D._cached(f'edgar/asr_doc/{adsh}_{fn}', build).text.iloc[0]
    for s in re.split(r'(?<=[.;])\s+(?=[A-Z])', txt):
        if not re.search(r'initial(ly)?\b', s, re.I) or not re.search(r'deliver|receiv', s, re.I): continue
        if not re.search(r'accelerated|ASR', s, re.I) and len(s) > 600: continue
        m = re.search(r'initial(?:ly)?\b.{0,160}?' + NUM.pattern, s, re.I)
        if not m: continue
        v = float(m.group(1).replace(',', '')) * {None: 1, 'million': 1e6, 'billion': 1e9}[m.group(2) and m.group(2).lower()]
        if v >= 1000: return v
    return np.nan
def shares_out(cik):
    def build():
        try: j = json.loads(get(f'https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/dei/EntityCommonStockSharesOutstanding.json'))
        except Exception: return pd.DataFrame(columns=['end', 'val'])
        r = [dict(end=u['end'], val=u['val']) for v in j['units'].values() for u in v]
        return pd.DataFrame(r, columns=['end', 'val'])
    s = D._cached(f'edgar/dei_shares/{int(cik)}', build)
    return s.assign(end=pd.to_datetime(s.end)).groupby('end').val.sum().sort_index()   # share classes summed per date
qts = [str(p) for p in pd.period_range('2016Q4', '2026Q3', freq='Q')]
def hits_or_skip(q, qt):   # efts sometimes answers 500 for a whole quarter: skipped, logged, not cached
    try: return hits(q, qt)
    except Exception as e: print('efts skip', q, qt, e, flush=True); return None
H = pd.concat([hits_or_skip(q, qt) for q in QS for qt in qts]).drop_duplicates('id')
H = H[H.ftype.str.startswith(('8-K', 'EX-99'))]
H['ticker'] = H.name.str.extract(r'\(([A-Z]{1,5})[,)]')[0]
H = H.dropna(subset=['ticker']).assign(filed=lambda x: pd.to_datetime(x.filed)).sort_values(['filed', 'ftype'])
print('docs', len(H), 'filings', H.id.str.split(':').str[0].nunique(), flush=True)
ev = []
for adsh, g in H.groupby(H.id.str.split(':').str[0], sort=False):
    v = np.nan
    for x in g.itertuples():
        try: v = initial_shares(x.id, x.cik)
        except Exception as e: print('skip', x.id, e, file=sys.stderr, flush=True)
        if v == v: break
    x = g.iloc[0]
    ev.append(dict(t=x.ticker, cik=x.cik, filed=x.filed, init=v))
E = pd.DataFrame(ev).sort_values('filed')
print('filings', len(E), 'with share count', E.init.notna().sum(), flush=True)
E = E.dropna(subset=['init'])
keep, last = [], {}
for tk, d in zip(E.t, E.filed):
    ok = tk not in last or (d - last[tk]).days > 90; keep.append(ok); last[tk] = d if ok else last[tk]
E = E[keep].copy()
def so(r):
    s = shares_out(r.cik); s = s[s.index <= r.filed]
    return s.iloc[-1] if len(s) and (r.filed - s.index[-1]).days < 400 else np.nan
E['shares'] = [so(r) for r in E.itertuples()]
E['ratio'] = E.init / E.shares
E = E[(E.ratio > 1e-4) & (E.ratio < .3)]
spy = D.bars('SPY', '2016-01-01').adj_close
rows = []
for r in E.itertuples():
    try: b = D.bars(r.t, '2016-01-01')
    except Exception as e: print('no bars', r.t, e, file=sys.stderr); continue
    i = b.index.searchsorted(r.filed, side='right')   # first session after the filing date
    if i >= len(b) or (b.index[i] - r.filed).days > 5: continue
    f = b.adj_close / b.close   # split factor for the raw open
    o, d0 = b.open.iloc[i] * f.iloc[i], b.index[i]
    so0 = spy.index.searchsorted(d0); spo = D.bars('SPY', '2016-01-01')
    out = dict(t=r.t, filed=r.filed, d0=d0, ratio=r.ratio,
               ann=b.adj_close.iloc[i - 1] / b.adj_close.iloc[i - 2] - 1 - (spy.iloc[so0 - 1] / spy.iloc[so0 - 2] - 1) if i >= 2 else np.nan)
    for n in (5, 21, 63):
        if i + n - 1 < len(b) and so0 + n - 1 < len(spy):
            sp = spy.iloc[so0 + n - 1] / (spo.open.iloc[so0] * spo.adj_close.iloc[so0] / spo.close.iloc[so0]) - 1
            out[f'x{n}'] = b.adj_close.iloc[i + n - 1] / o - 1 - sp
    rows.append(out)
R = pd.DataFrame(rows); R['oos'] = R.filed >= '2024-01-01'
R['terc'] = R.groupby(R.filed.dt.year).ratio.transform(lambda s: pd.qcut(s.rank(method='first'), 3, labels=False) if len(s) >= 3 else 1)
R.to_csv('engine/reports/asr_initial_delivery_rows.csv', index=False)
out = [f'ASR 8-Ks with an initial delivery count: {len(E)} events after 90-day dedupe, {len(R)} with bars; '
       f'initial delivery / shares outstanding median {R.ratio.median():.2%} (p90 {R.ratio.quantile(.9):.2%})',
       'excess over SPY from the next open, by tercile of the ratio within year (0 = smallest); filing-day excess = ann']
def line(v):
    v = v.dropna()
    if not len(v): return 'n 0'
    top = v.abs().nlargest(max(1, len(v) // 20)).index
    return (f'n {len(v):3d} median {v.median():+.2%} mean {v.mean():+.2%} t {v.mean() / v.std() * len(v) ** .5:+.1f} '
            f'win {(v > 0).mean():.0%} mean ex-top5%|abs| {v.drop(top).mean():+.2%}')
for c in ('ann', 'x5', 'x21', 'x63'):
    out.append(f'\n== {c}')
    for tc, g in R.groupby('terc'):
        for o, h in g.groupby('oos'):
            out.append(f'  terc {tc} {"OOS" if o else "IS "} {line(h[c])}')
    for o, h in R.groupby('oos'):
        d = h[h.terc == 2][c].median() - h[h.terc == 0][c].median()
        out.append(f'  top - bottom median {"OOS" if o else "IS "} {d:+.2%}')
print('\n'.join(out))
open('engine/reports/asr_initial_delivery.txt', 'w').write('\n'.join(out) + '\n')
