"""The four SEC-fundamentals long legs that beat the equal-weight universe in sec_factors.py / sec_fetched.py (2026-12-26):
R&D jump (12-26 #63), low net operating assets (12-26 #64), days-sales-outstanding jump reversed as a long leg (12-26 #60),
largest diluted-vs-basic share gap reversed as a long leg (12-26 #66).
1) style check: monthly excess vs the EW top-1000 universe regressed on (QQQ - EW universe): is it just a Nasdaq/growth tilt?
2) MAIN strategy overlay (mixh.overlay, refit, IS 2020-23 / OOS 2024+, ex best 10 days) of the daily EW stream, held every day,
   vs the same overlay with plain QQQ shares and with the EW universe (controls). 3 controls + 4 streams.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/sec_mix.py"""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b'); sys.path.insert(0, 'engine/experiments/ideas100')
import numpy as np, pandas as pd
import sec_lib as L
import h as HH

P = L.panel(); M = P.months; U = L.univ(P, 1000)
sn = lambda df, col='val', stale=7: L.snap(df, col, M, stale)
REVT = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet']
rev, rd = L.ttm(REVT, 'max'), L.ttm('ResearchAndDevelopmentExpense')
at, ar, eq, cash = L.inst('Assets'), L.inst('AccountsReceivableNetCurrent'), L.inst('StockholdersEquity'), L.inst('CashAndCashEquivalentsAtCarryingValue')
debt = L.inst(['LongTermDebt', 'LongTermDebtNoncurrent'])


def yoy(df, k=4):
    d = L.lagq(df, k); d['val'] = d.val / d.prev - 1
    return d[d.prev > 0]


d = L.combine(yoy(rd), at, rd, names=['g', 'ta', 'r']); d['val'] = ((d.g > .05) & (d.r / d.ta > .05)).astype(float)
rj = sn(d.assign(val=d.val.where((d.ta > 0) & (d.r > 0))))
d = L.combine(at, cash, debt, eq, names=['ta', 'c', 'dbt', 'e'], opt=('c', 'dbt')).fillna({'c': 0, 'dbt': 0})
d['noa'] = (d.ta - d.c) - (d.ta - d.dbt - d.e)
d = d.merge(d.assign(q=d.q + 12)[['cik', 'q', 'ta']].rename(columns={'ta': 'tap'}), on=['cik', 'q']); d['val'] = d.noa / d.tap
noa = sn(d[d.tap > 0])
d = L.combine(yoy(ar), yoy(rev), names=['a', 's']); d['val'] = d.a - d.s
dso = sn(d)
dl = L.combine(L.qser('WeightedAverageNumberOfDilutedSharesOutstanding'), L.qser('WeightedAverageNumberOfSharesOutstandingBasic'), names=['dl', 'b'])
dl = dl[dl.b > 0]; dl['val'] = (dl.dl / dl.b - 1).clip(-.5, 1)
gap = sn(dl, stale=4)

SEL = {'R&D jump': (rj.eq(1) & U), 'low net operating assets': L.selq(P, noa, U, top=False),
       'DSO jump (long)': (dso.gt(.2) & U), 'dilution gap top quintile': L.selq(P, gap, U)}
qm = HH.px('QQQ'); qm = qm.groupby(qm.index.to_period('M')).last().pct_change().shift(-1).reindex(M)
uw = P.r1.where(U).mean(1)
print('style check: monthly excess vs EW top-1000 = a + b * (QQQ - EW top-1000), 2012-01..2026-10')
for k, s in SEL.items():
    ex = (P.r1.where(s).mean(1) - uw); z = pd.DataFrame({'y': ex, 'x': qm - uw})
    z = z[(z.index >= pd.Period('2012-01', 'M'))].dropna()
    for nm, zz in (('all', z), ('IS<2024', z[z.index < pd.Period('2024-01', 'M')]), ('OOS', z[z.index >= pd.Period('2024-01', 'M')])):
        b = np.polyfit(zz.x, zz.y, 1); res = zz.y - b[0] * zz.x - b[1]
        print(f"  {k:28s} {nm:8s} beta to QQQ-EW {b[0]:+.2f}  alpha {b[1]*100:+.2f}%/mo t {b[1]/res.std()*len(zz)**.5:+.1f}  corr {zz.corr().iloc[0,1]:+.2f}")
STREAMS = {k: L.daily_port(P, s).astype(float) for k, s in SEL.items()}
STREAMS['EW top-1000 universe (control)'] = L.daily_port(P, U)
del P, U, L

exec(open('engine/experiments/ideas100b/mixh.py').read())
print(HDR)
main()
one = pd.Series(1., ix)
qq = HH.px('QQQ').pct_change().reindex(ix).fillna(0)
overlay('MAIN + QQQ shares overlay (control)', {'qqq': (qq, one)})
for k, s in STREAMS.items():
    r = pd.to_numeric(s, errors='coerce').astype(float).reindex(ix).fillna(0.0)
    row(f'  alone: {k}', r - bill)
    overlay(f'MAIN + {k} shares overlay', {k: (r, one)})
