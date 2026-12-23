# Credit-card lender signal from monthly charge-off/delinquency filings (List 9 #6). Trust 10-D exhibits vary by trust and
# need per-trust table parsing, so this uses the issuer's own monthly 8-K (Item 7.01, EX-99.1 "Monthly Charge-Off and
# Delinquency Metrics"), which carries the same card numbers with an acceptance timestamp. Capital One (CIK 927628)
# domestic card: net charge-off rate and 30+ day delinquency rate. Signal = seasonally adjusted surprise: this month's
# change minus the same calendar month's change a year earlier. Entry: first open after acceptance. COF minus XLF
# (bank sector) 1/5/21 sessions; filings within 3 sessions of an earnings date dropped. Output: card_metrics.txt
import json, re, time, urllib.request, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.auditor_scan import UA
from engine.experiments.list9.ev import tails
CIK = 927628
def get(u): time.sleep(.3); return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
def filings():
    def build():
        s = json.loads(get(f'https://data.sec.gov/submissions/CIK{CIK:010d}.json'))['filings']
        parts = [s['recent']] + [json.loads(get(f'https://data.sec.gov/submissions/{f["name"]}')) for f in s['files']]
        f = pd.concat([pd.DataFrame({k: p[k] for k in ('form', 'items', 'acceptanceDateTime', 'accessionNumber')}) for p in parts])
        return f[(f.form == '8-K') & f['items'].str.contains('7.01') & ~f['items'].str.contains('2.02')].reset_index(drop=True)
    return D._cached(f'edgar/cof_monthly_8k_{D._today():%Y%m}', build)
RX = re.compile(r'Domestic(?: Card)?\s*\$?\s*[\d,]+\s*\$?\s*[\d,]+\s*\$?\s*[\d,]+\s*([\d.]+)\s*%?\s*\$?\s*[\d,]+\s*([\d.]+)')
def metrics(acc):
    def build():
        a = acc.replace('-', ''); base = f'https://www.sec.gov/Archives/edgar/data/{CIK}/{a}'
        names = [x['name'] for x in json.loads(get(f'{base}/index.json'))['directory']['item']]
        for n in [n for n in names if re.search(r'ex-?99', n, re.I) and n.endswith('htm')]:
            t = re.sub(r'<[^>]+>', ' ', get(f'{base}/{n}').decode('latin1'))
            t = re.sub(r'(&#160;|&nbsp;|&#58;|\s)+', ' ', t)
            per = re.search(r'month ended (\w+ \d+, \d{4})', t); m = RX.search(t)
            if per and m and 'Charge-Off' in t:
                return pd.DataFrame([dict(period=per.group(1), nco=float(m.group(1)), dq=float(m.group(2)))])
        return pd.DataFrame(columns=['period', 'nco', 'dq'])
    return D._cached(f'edgar/cof_monthly/{acc}', build)
F = filings(); rows = []
for _, f in F.iterrows():
    try: x = metrics(f.accessionNumber)
    except Exception as e: print('skip', f.accessionNumber, e, flush=True); continue
    if len(x): rows.append(dict(acc=pd.Timestamp(f.acceptanceDateTime).tz_convert('America/New_York'), **x.iloc[0]))
M = pd.DataFrame(rows); M['period'] = pd.to_datetime(M.period).dt.to_period('M')
M = M.sort_values('acc').drop_duplicates('period', keep='first').set_index('period').sort_index()
M = M.reindex(pd.period_range(M.index.min(), M.index.max(), freq='M'))
for c in ('nco', 'dq'): M[f's_{c}'] = M[c].diff() - M[c].diff().shift(12)   # change vs the same month's change last year
M = M.dropna(subset=['acc', 's_dq'])
b, x = D.bars('COF', start='2012-01-01'), D.bars('XLF', start='2012-01-01')
earn = pd.to_datetime(D.earnings('COF').report_date)
rows = []
for p, m in M.iterrows():
    a = m.acc; d = a.tz_localize(None).normalize()
    i = b.index.searchsorted(d + pd.Timedelta(days=1) if a.hour >= 9 else d)   # filed before 09:00 -> same-day open
    if i + 21 >= len(b) or any(abs((b.index[i] - e).days) <= 4 for e in earn): continue
    r = lambda h: (b.close.iloc[i + h - 1] / b.open.iloc[i] - 1) - (x.close.asof(b.index[i + h - 1]) / x.open.asof(b.index[i]) - 1)
    rows.append(dict(p=str(p), d=b.index[i], nco=m.nco, dq=m.dq, s_nco=m.s_nco, s_dq=m.s_dq, f1=r(1), f5=r(5), f21=r(21)))
R = pd.DataFrame(rows); R.to_csv('engine/reports/card_metrics_rows.csv', index=False)
out = [f'COF monthly 8-Ks with metrics: {len(M)} months {M.index.min()}..{M.index.max()}; usable (not near earnings) {len(R)}',
       f'rank corr s_dq vs f5 {R.s_dq.rank().corr(R.f5.rank()):+.2f}, vs f21 {R.s_dq.rank().corr(R.f21.rank()):+.2f}; '
       f's_nco vs f5 {R.s_nco.rank().corr(R.f5.rank()):+.2f}, vs f21 {R.s_nco.rank().corr(R.f21.rank()):+.2f}']
for sig in ('s_dq', 's_nco'):
    q = pd.qcut(R[sig].rank(method='first'), 3, labels=['better', 'mid', 'worse'])
    out.append(f'\n== {sig} terciles (worse = delinquency/charge-offs rising faster than seasonal), COF minus XLF')
    for lab in ('worse', 'better'):
        g = R[q == lab]
        for h in (1, 5, 21):
            out.append(f'  {lab:6s} {h:2d}d ' + tails(g[f'f{h}'], 'all') + ' || ' + tails(g[g.d < '2024'][f'f{h}'], 'IS') + ' || ' + tails(g[g.d >= '2024'][f'f{h}'], 'OOS'))
print('\n'.join(out)); open('engine/reports/card_metrics.txt', 'w').write('\n'.join(out) + '\n')
