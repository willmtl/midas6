# Corn vs soybeans after opposite USDA WASDE revisions of US ending stocks (current projection year: this month's
# number vs last month's, both printed in the same report, so first-print and point-in-time). Report text archive from
# Cornell ESMIS (usda.library.cornell.edu). Release 12:00 ET. Instruments: CORN / SOYB ETFs (front futures rolls).
# Pair = long the crop whose stocks were cut, short the one raised (opposite-sign revisions only); reaction = prior
# close -> report-day close, drift = report-day close -> +5 / +20 sessions. Output: engine/reports/wasde_corn_soy.txt
import re, json, time, urllib.request, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l4.common import line
H = {'User-Agent': 'research william2@webisoft.com'}
def get(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60).read()
        except Exception:
            if k == 3: raise
            time.sleep(5)
def urls():   # ESMIS API (the Cornell HTML pager ignores ?page=); 25 releases per page, newest first; pages 0-10 reach ~2008
    def build():
        out = []
        for p in range(0, 11):
            for r in json.loads(get(f'https://esmis.nal.usda.gov/api/v1/release/findByPubId/3t945q76s?page={p}'))['results']:
                t = [f for f in r['files'] if f.endswith('.txt')]
                if t: out.append(dict(u=t[0], date=pd.Timestamp(r['release_datetime'][:10])))
            time.sleep(.3)
        return pd.DataFrame(out)
    return D._cached('wasde/api_urls', build)
def ending(txt, table, crop):
    i = txt.find(table)
    if i < 0: return None
    j = txt.find(crop, i)
    for l in txt[j:j + 4000].splitlines():
        if l.startswith('Ending Stocks'):
            v = [float(x.replace(',', '')) for x in re.findall(r'[\d,]+\.?\d*', l[13:])]
            return v if len(v) == 4 else None
    return None
def parse(u, date):
    def build():
        t = get(u).decode('latin1')
        c = ending(t, 'Corn Supply and Use', '\nCORN') or ending(t, 'Feed Grain and Corn', 'CORN')
        s = ending(t, 'Soybeans and Products Supply and Use', 'SOYBEANS')
        return pd.DataFrame([dict(date=date, c_last=c[2] if c else np.nan, c_now=c[3] if c else np.nan,
                                  s_last=s[2] if s else np.nan, s_now=s[3] if s else np.nan)])
    return D._cached('wasde/r_' + u.split('/')[-1][:-4] + '_' + u.split('/')[-2], build)
U = urls(); U = U[U.date >= '2010-01-01']
W = pd.concat([parse(x.u, x.date) for x in U.itertuples()], ignore_index=True).drop_duplicates('date').sort_values('date')
W['dc'] = W.c_now / W.c_last - 1; W['ds'] = W.s_now / W.s_last - 1
P = pd.DataFrame({t: D.bars(t, '2010-06-01').close for t in ('CORN', 'SOYB')}).dropna()
cal = P.index
out = [f'reports parsed {len(W)} ({W.date.min().date()}..{W.date.max().date()}), with both revisions {W.dropna().shape[0]}, '
       f'in CORN/SOYB era {W.dropna()[W.dropna().date >= cal[0]].shape[0]}']
rows = []
for _, x in W.dropna().iterrows():
    if x.date < cal[0] or x.date > cal[-21] or x.date not in cal: continue
    i = cal.get_loc(x.date)
    r = lambda a, b: P.SOYB.iloc[b] / P.SOYB.iloc[a] - P.CORN.iloc[b] / P.CORN.iloc[a]   # soy minus corn
    s = np.sign(x.dc) - np.sign(x.ds)    # +2: corn stocks up / soy down -> long soy short corn
    rows.append(dict(d=x.date, dc=x.dc, ds=x.ds, opp=abs(s) == 2, s=np.sign(s), r0=r(i - 1, i), r5=r(i, i + 5), r20=r(i, i + 20)))
R = pd.DataFrame(rows).set_index('d')
o = R[R.opp]
out.append(f'opposite-sign revisions: {len(o)}; median |corn rev| {o.dc.abs().median():.1%} |soy rev| {o.ds.abs().median():.1%}')
for c, lab in (('r0', 'reaction (prior close -> report close)'), ('r5', 'drift report close -> +5'), ('r20', 'drift report close -> +20')):
    out.append(line(f'opposite, signed {lab[:22]}', (o.s * o[c] * 1e4).rename(None)))
    a = R[~R.opp & (R.dc != R.ds)]
    out.append(line(f'  same-sign/other, (dc-ds) sign {c}', (np.sign(a.dc - a.ds) * a[c] * 1e4)))
out.append(f'corr(dc - ds, reaction) all reports {(R.dc - R.ds).corr(R.r0):+.3f}; with drift r5 {(R.dc - R.ds).corr(R.r5):+.3f} r20 {(R.dc - R.ds).corr(R.r20):+.3f}')
print('\n'.join(out)); open('engine/reports/wasde_corn_soy.txt', 'w').write('\n'.join(out) + '\n')
