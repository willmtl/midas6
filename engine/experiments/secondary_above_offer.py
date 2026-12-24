# Follow-on (secondary) offerings that trade above the offer price. EDGAR full-text search: 8-K press releases (EX-99)
# matching "announces pricing" + "public offering" + "common stock", 2017+. Offer price parsed from the release text.
# Liquid names only (offer >= $10, 20d median dollar volume >= $20M before the deal, offer within 0.6-1.2x prior close).
# Pricing is usually after the close with the 8-K filed that evening or the next morning, so s1 = first session AFTER the
# filing date and s2 = the next one are both post-pricing. Held = s1 and s2 closes above the offer; broke = both below.
# Forward excess return from the s2 close over +5 / +20 sessions vs beta x SPY (250d beta). Shares/ETF level only.
# Output: engine/reports/secondary_above_offer.txt
import re, json, time, urllib.request, urllib.parse, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.auditor_scan import UA
from engine.experiments.l4.common import line
Q = '"announces pricing" "public offering" "common stock"'
def get(u):
    for k in range(4):
        try:
            time.sleep(.15); return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
        except Exception:
            if k == 3: raise
            time.sleep(3)
def month(m):
    a = pd.Period(m, 'M')
    def build():
        out, k = [], 0
        while True:
            try: h = json.loads(get('https://efts.sec.gov/LATEST/search-index?' + urllib.parse.urlencode(dict(
                q=Q, forms='8-K', dateRange='custom', startdt=str(a.start_time.date()), enddt=str(a.end_time.date()), **{'from': k}))))['hits']
            except Exception: print('efts page failed', m, k, flush=True); return pd.DataFrame(out, columns=['id', 'cik', 'tk', 'filed'])   # rare persistent 500s: keep what was paged
            for x in h['hits']:
                s = x['_source']
                if not s.get('file_type', '').startswith('EX-99') or not s.get('ciks'): continue
                t = [re.search(r'\(([A-Z][A-Z.\-]{0,5})[,)]', n) for n in s['display_names']]
                t = [x.group(1) for x in t if x]
                if t: out.append(dict(id=x['_id'], cik=s['ciks'][0].lstrip('0'), tk=t[0], filed=s['file_date']))
            k += 100
            if k >= min(h['total']['value'], 10000) or not h['hits']: return pd.DataFrame(out, columns=['id', 'cik', 'tk', 'filed'])
    return D._cached(f'edgar/sec_offer/{m}', build)
PX = [r'public offering price (?:of|is|was) \$\s?([\d,]+\.\d+)', r'price to the public of \$\s?([\d,]+\.\d+)',
      r'priced at \$\s?([\d,]+\.\d+) per share', r'at a price of \$\s?([\d,]+\.\d+) per share', r'\$\s?([\d,]+\.\d+) per share']
def offer(r):
    def build():
        acc, fn = r.id.split(':')
        t = re.sub(r'<[^>]+>|&nbsp;|&#160;', ' ', get(f'https://www.sec.gov/Archives/edgar/data/{r.cik}/{acc.replace("-", "")}/{fn}').decode('latin1'))
        t = re.sub(r'\s+', ' ', t)
        for p in PX:
            m = re.search(p, t)
            if m: return pd.DataFrame([dict(px=float(m.group(1).replace(',', '')), pref='preferred' in t[:600].lower())])
        return pd.DataFrame([dict(px=np.nan, pref=False)])
    return D._cached(f'edgar/sec_offer_px/{r.id.replace(":", "_")}', build)
E = pd.concat([month(str(p)) for p in pd.period_range('2017-01', '2026-11', freq='M')]).drop_duplicates('id')
E['filed'] = pd.to_datetime(E.filed)
E = E.sort_values('filed').drop_duplicates(['tk', 'filed'])
spy = D.bars('SPY', '2016-01-01').close
rows, nb = [], dict(hits=len(E), nobars=0, illiq=0, nopx=0, badpx=0)
for tk, g in E.groupby('tk'):
    try: b = D.bars(tk, '2016-06-01')
    except Exception: b = None
    if b is None or len(b) < 300: nb['nobars'] += len(g); continue
    c, dv = b.close, (b.close * b.volume).rolling(20).median()
    for r in g.itertuples():
        i0 = c.index.searchsorted(r.filed) - 1          # last session before the filing date
        if i0 < 250 or i0 + 25 >= len(c): continue
        if c.iloc[i0] < 10 or dv.iloc[i0] < 20e6: nb['illiq'] += 1; continue
        o = offer(r).iloc[0]
        if not np.isfinite(o.px) or o.pref: nb['nopx'] += 1; continue
        if not .6 <= o.px / c.iloc[i0] <= 1.2: nb['badpx'] += 1; continue
        i1 = c.index.searchsorted(r.filed, 'right'); i2 = i1 + 1     # first two sessions after the filing date
        if i2 + 20 >= len(c): continue
        ret = c.pct_change().iloc[i0 - 250:i0]; sr = spy.pct_change().reindex(ret.index)
        beta = ret.cov(sr) / sr.var()
        ex = lambda n: (c.iloc[i2 + n] / c.iloc[i2] - 1 - beta * (spy.asof(c.index[i2 + n]) / spy.asof(c.index[i2]) - 1)) * 1e4
        rows.append(dict(d=c.index[i2], tk=tk, disc=o.px / c.iloc[i0] - 1, held=(c.iloc[i1] > o.px) & (c.iloc[i2] > o.px),
                         broke=(c.iloc[i1] < o.px) & (c.iloc[i2] < o.px), x5=ex(5), x20=ex(20)))
R = pd.DataFrame(rows).set_index('d').sort_index()
out = [f'funnel {nb}; usable deals {len(R)} ({R.index[0].date()}..{R.index[-1].date()}), median discount {R.disc.median():+.1%}, '
       f'held above offer {R.held.mean():.0%}, broke {R.broke.mean():.0%}; bp excess vs beta x SPY from the s2 close']
for lab, g in (('held above offer', R[R.held]), ('broke below offer', R[R.broke]), ('all deals', R)):
    for n in ('x5', 'x20'): out.append(line(f'{lab} {n}', g[n]))
h = R[R.held]
out.append(line('held, discount <= -5% x20', h[h.disc <= -.05].x20)); out.append(line('held, discount > -5% x20', h[h.disc > -.05].x20))
out.append(line('held minus broke (paired by month) x20', (R[R.held].x20.groupby(pd.Grouper(freq='ME')).mean() - R[R.broke].x20.groupby(pd.Grouper(freq='ME')).mean()).dropna()))
top = h.x20.abs().nlargest(5)
out.append('held x20 top-5 |abs|: ' + ', '.join(f'{h.tk[d] if np.ndim(h.tk[d]) == 0 else h.tk[d].iloc[0]} {d.date()} {v:+.0f}' for d, v in h.x20[top.index].items()))
print('\n'.join(out)); open('engine/reports/secondary_above_offer.txt', 'w').write('\n'.join(out) + '\n')
