"""Idea 67 (new_ideas_2026-12-26.md): late 10-Q vs own history. Filing lag (filing date - period end) of each original 10-Q vs
the same fiscal quarter a year earlier: 5+ days later -> avoid; 5+ days earlier -> long. Event study: enter at the close of the
session after the filing date, hold 20 / 60 sessions, excess vs the equal-weight top-1000 universe (daily), names in the top-1000
universe at the filing month-end before. Data: SEC submissions API (filings.parquet, sec_fetch_extra.py subs), current ticker
list (survivorship). Also a monthly avoid filter (flag = late 10-Q filed in the last 3 months).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/sec_late10q.py"""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
import numpy as np, pandas as pd
import sec_lib as L
from sec_lib import say

P = L.panel(); M = P.months; U = L.univ(P, 1000)
f = pd.read_parquet(L.X + 'filings.parquet')
q = f[(f.form == '10-Q') & f.reportDate.notna()].drop_duplicates(['cik', 'reportDate']).copy()
q['lag'] = (q.filingDate - q.reportDate).dt.days
q = q[(q.lag > 0) & (q.lag < 200)].sort_values(['cik', 'reportDate'])
p = q[['cik', 'reportDate', 'lag']].rename(columns={'reportDate': 'rp', 'lag': 'lag_p'})
q['rp_t'] = q.reportDate - pd.Timedelta(days=365)
q = pd.merge_asof(q.sort_values('rp_t'), p.sort_values('rp'), left_on='rp_t', right_on='rp', by='cik', direction='nearest',
                  tolerance=pd.Timedelta(days=20)).dropna(subset=['lag_p'])
q['d'] = q.lag - q.lag_p
q = q[q.filingDate >= '2012-01-01']
say(f"10-Qs with a year-ago match: {len(q)}, {q.cik.nunique()} companies; filing-lag change: late >= 5 days {(q.d >= 5).mean():.1%}, "
    f"early <= -5 days {(q.d <= -5).mean():.1%}")
days = P.rd.index
ew = L.daily_port(P, U).astype(float)
R = P.rd
inU = U.stack(); inU = set(inU[inU].index)          # (month, cik)
rows = []
for cik, fd, d in zip(q.cik, q.filingDate, q.d):
    if cik not in R.columns or (pd.Period(fd, 'M') - 1, cik) not in inU:
        continue
    i = days.searchsorted(fd, side='right')         # first session after the filing date: enter at its close
    for h in (20, 60):
        if i + h >= len(days):
            continue
        r = R[cik].iloc[i + 1:i + 1 + h].fillna(0); b = ew.iloc[i + 1:i + 1 + h].fillna(0)
        rows.append((cik, fd, d, h, (1 + r).prod() - 1 - ((1 + b).prod() - 1)))
ev = pd.DataFrame(rows, columns=['cik', 'fd', 'd', 'h', 'x'])
fm = lambda s: f"n {len(s)} mean {s.mean()*100:+.2f}% med {s.median()*100:+.2f}% t {s.mean()/s.std()*len(s)**.5:+.1f} hit {(s>0).mean():.0%}" if len(s) > 2 else 'n/a'
for h in (20, 60):
    e = ev[ev.h == h]; IS = e.fd < '2024-01-01'
    say(f"\n-- hold {h} sessions, excess vs EW top-1000")
    for nm, sub in (('late >= 5 days (avoid leg; want < 0)', e[e.d >= 5]), ('early <= -5 days (long leg)', e[e.d <= -5]),
                    ('within +-4 days (control)', e[e.d.abs() < 5]), ('late >= 15 days', e[e.d >= 15])):
        i_ = sub.fd < '2024-01-01'
        say(f"   {nm:38s} all {fm(sub.x)} | IS {fm(sub.x[i_])} | OOS {fm(sub.x[~i_])} | drop best 10: {sub.x.drop(sub.x.nlargest(10).index).mean()*100:+.2f}%")
# monthly avoid filter
q['m'] = q.filingDate.dt.to_period('M')
late = q[q.d >= 5]
fl = np.zeros(U.shape, bool)
for k in range(3):
    z = late.assign(m=late.m + k)
    z = z[z.m.isin(M) & z.cik.isin(U.columns)]
    fl[M.get_indexer(z.m), U.columns.get_indexer(z.cik)] = True
fl = pd.DataFrame(fl, index=M, columns=U.columns)
say('')
L.avoid('late 10-Q in the last 3 months (monthly avoid filter)', P, fl, U, start='2012-01')
early = q[q.d <= -5]; fe = np.zeros(U.shape, bool)
for k in range(3):
    z = early.assign(m=early.m + k); z = z[z.m.isin(M) & z.cik.isin(U.columns)]
    fe[M.get_indexer(z.m), U.columns.get_indexer(z.cik)] = True
fe = pd.DataFrame(fe, index=M, columns=U.columns)
L.avoid('early 10-Q in the last 3 months (read the flagged line as the long leg)', P, fe, U, start='2012-01')
open('engine/reports/ideas100b_sec_late10q.txt', 'w').write('\n'.join(L.OUT) + '\n')
