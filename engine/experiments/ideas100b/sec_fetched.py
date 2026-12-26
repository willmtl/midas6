"""SEC-fundamentals ideas on the extra XBRL frames fetched 2026-12-26 by sec_fetch_extra.py (new_ideas_2026-12-26.md):
  53 billings growth minus revenue growth, 54 remaining performance obligation acceleration, 55 stock-compensation-adjusted
  free-cash-flow yield, 58 goodwill impairment kitchen sink (event, buy 20-60 sessions after), 61 capex-to-depreciation harvest,
  66 diluted-vs-basic share gap (avoid filter).
Same harness and caveats as sec_factors.py (sec_lib: top 1000 by $ volume, current ticker list = survivorship bias, frames not
point-in-time, 45/90-day lag).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/sec_fetched.py"""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
import numpy as np, pandas as pd
import sec_lib as L
from sec_lib import say

P = L.panel(); M = P.months
U = L.univ(P, 1000)
START = '2012-01'
sn = lambda df, col='val', stale=7: L.snap(df, col, M, stale)
REVT = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet']
rev = L.ttm(REVT, 'max')
cfo = L.ttm('NetCashProvidedByUsedInOperatingActivities')
eq = L.inst('StockholdersEquity')


def lagv(df, k, nm='prev'):
    o = df[['cik', 'q', 'val']].copy(); o['q'] = o.q + 3 * k
    return o.rename(columns={'val': nm})


R = {}
# ---------------------------------------------------------------- 53 billings
say('\n== 53 billings growth minus revenue growth: billings = TTM revenue + (deferred revenue now - 4 quarters ago); '
    'deferred revenue = ContractWithCustomerLiabilityCurrent, else DeferredRevenueCurrent; names with deferred revenue >= 5% of revenue')
dr = L.inst(['ContractWithCustomerLiabilityCurrent', 'DeferredRevenueCurrent'])
d = L.combine(rev, dr, names=['r', 'dr'])
for k in (4, 8):
    d = d.merge(lagv(dr, k, f'dr{k}'), on=['cik', 'q'])
d = d.merge(lagv(rev, 4, 'r4'), on=['cik', 'q'])
d = d[(d.r > 0) & (d.r4 > 0) & (d.dr >= .05 * d.r)]
b, b4 = d.r + d.dr - d.dr4, d.r4 + d.dr4 - d.dr8
d['val'] = (b / b4 - 1) - (d.r / d.r4 - 1)
d = d[b4 > 0]
bil = sn(d)
say(f"  coverage in universe: {(bil.notna() & U).sum(1)[M >= pd.Period(START, 'M')].mean():.0f} names/month")
R['53 billings'] = L.xs('billings growth - revenue growth, top quintile (deferred-revenue names)', P, bil, U, start=START)
L.xs('  variant: billings growth itself, top quintile', P, sn(d.assign(val=b / b4 - 1)), U, start=START)

# ---------------------------------------------------------------- 54 RPO acceleration
say('\n== 54 remaining performance obligation acceleration: year-over-year RPO growth now minus one quarter earlier, top quintile')
rpo = L.inst('RevenueRemainingPerformanceObligation')
d = rpo.merge(lagv(rpo, 4, 'p4'), on=['cik', 'q']).merge(lagv(rpo, 1, 'p1'), on=['cik', 'q']).merge(lagv(rpo, 5, 'p5'), on=['cik', 'q'])
d = d[(d.p4 > 0) & (d.p5 > 0) & (d.val > 0)]
d['g'] = d.val / d.p4 - 1; d['g1'] = d.p1 / d.p5 - 1
d['val'] = d.g - d.g1
acc = sn(d)
say(f"  coverage in universe: {(acc.notna() & U).sum(1)[M >= pd.Period('2018-01', 'M')].mean():.0f} names/month (2018+)")
R['54 RPO acceleration'] = L.xs('RPO growth acceleration top quintile', P, acc, U, start='2018-01')
L.xs('  variant: RPO growth level top quintile', P, sn(d.assign(val=d.g)), U, start='2018-01')

# ---------------------------------------------------------------- 55 SBC-adjusted FCF yield
say('\n== 55 stock-compensation-adjusted free-cash-flow yield: (operating cash flow - capex - stock comp) TTM / market cap, top quintile')
capex, sbc = L.ttm('PaymentsToAcquirePropertyPlantAndEquipment'), L.ttm('ShareBasedCompensation')
d = L.combine(cfo, capex, sbc, names=['c', 'x', 's'], opt=('x', 's'))
d = d.fillna({'x': 0, 's': 0})
fcf_s = sn(d.assign(val=d.c - d.x - d.s)); fcf = sn(d.assign(val=d.c - d.x))
R['55 SBC-adjusted FCF yield'] = L.xs('(FCF - stock comp) / market cap top quintile', P, fcf_s / P.mcap, U, start=START)
L.xs('  control: plain FCF / market cap top quintile', P, fcf / P.mcap, U, start=START)

# ---------------------------------------------------------------- 61 capex / D&A harvest
say('\n== 61 capex-to-depreciation harvest: TTM capex / D&A < 1.0 now after a peak > 1.5 in the prior 4-12 quarters; long flagged names')
da = L.ttm(['DepreciationDepletionAndAmortization', 'DepreciationAndAmortization'])
d = L.combine(capex, da, names=['x', 'a']); d = d[d.a > 0]; d['val'] = d.x / d.a
w = d.pivot(index='q', columns='cik', values='val'); w = w.reindex(pd.period_range(w.index.min(), w.index.max(), freq='M'))
pk = pd.concat([w.shift(3 * k) for k in range(4, 13)]).groupby(level=0).max()
fl = ((w < 1.0) & (pk > 1.5)).astype(float).where(w.notna() & pk.notna())
dd = fl.stack().rename('val').reset_index().rename(columns={'level_0': 'q'}).merge(d[['cik', 'q', 'avail']], on=['cik', 'q'])
hv = sn(dd)
R['61 capex harvest'] = L.avoid('capex harvest names, as a long leg (flagged line)', P, hv.eq(1), U & hv.notna(), start=START)
L.xs('  variant: lowest capex/D&A quintile (no cycle condition)', P, sn(d), U, top=False, start=START)

# ---------------------------------------------------------------- 66 diluted vs basic gap
say('\n== 66 diluted-vs-basic share gap: latest-quarter weighted diluted / basic shares - 1 > 3%, avoid filter')
dil = L.qser('WeightedAverageNumberOfDilutedSharesOutstanding'); bas = L.qser('WeightedAverageNumberOfSharesOutstandingBasic')
d = L.combine(dil, bas, names=['dl', 'b']); d = d[d.b > 0]; d['val'] = (d.dl / d.b - 1).clip(-0.5, 1)
gap = sn(d, stale=4)
R['66 dilution gap'] = L.avoid('diluted/basic - 1 > 3%', P, gap.gt(.03), U & gap.notna(), start=START)
L.xs('  variant: largest gap quintile as a long leg', P, gap, U, start=START)

# ---------------------------------------------------------------- 58 goodwill impairment
say('\n== 58 goodwill impairment kitchen sink: impairment > 10% of equity, first in 3 years; enter 20 sessions after the '
    'availability date (45/90-day lag), hold to session 60; excess vs top-1000 equal-weight daily')
gi = L.qser('GoodwillImpairmentLoss')
e = gi.merge(eq[['cik', 'q', 'val']].rename(columns={'val': 'e'}), on=['cik', 'q'], how='left')
e = e.merge(eq.assign(q=eq.q + 3)[['cik', 'q', 'val']].rename(columns={'val': 'e1'}), on=['cik', 'q'], how='left')
e['eqv'] = e.e.fillna(e.e1)
e = e[(e.val > 0) & (e.eqv > 0) & (e.val > .1 * e.eqv)].sort_values(['cik', 'q'])
prev = e.groupby('cik').q.shift(1)
e = e[prev.isna() | ((e.q - prev).apply(lambda x: x.n if pd.notna(x) else 99) > 36)]
days = P.rd.index
ew = L.daily_port(P, U)
rows = []
for cik, q, av in zip(e.cik, e.q, e.avail):
    if cik not in P.rd.columns or av < pd.Timestamp(START):
        continue
    i = days.searchsorted(av)
    if i + 60 >= len(days):
        continue
    mo = days[i].to_period('M') - 1
    if mo not in U.index or not U.at[mo, cik]:
        continue
    r = P.rd[cik].iloc[i + 20:i + 61]
    if r.isna().sum() > 5:
        continue
    rr = (1 + r.fillna(0)).prod() - 1; br = (1 + ew.iloc[i + 20:i + 61].fillna(0)).prod() - 1
    rows.append((cik, days[i], rr, br))
ev = pd.DataFrame(rows, columns=['cik', 'd', 'r', 'b']); ev['x'] = ev.r - ev.b
IS = ev.d < '2024-01-01'
f = lambda s: f"n {len(s)} mean {s.mean()*100:+.2f}% med {s.median()*100:+.2f}% t {s.mean()/s.std()*len(s)**.5:+.1f} hit {(s>0).mean():.0%}" if len(s) > 2 else 'n/a'
say(f"  events in the top-1000 universe: {f(ev.x)}")
say(f"  IS <2024: {f(ev.x[IS])} | OOS 2024+: {f(ev.x[~IS])}")
say(f"  drop the 10 best events: mean {ev.x.drop(ev.x.nlargest(10).index).mean()*100:+.2f}%")
say('  by year: ' + str(ev.groupby(ev.d.dt.year).x.agg(['size', 'mean', 'median']).round(3).to_dict('index')))
R['58 goodwill impairment'] = ev

import pickle
pickle.dump(R, open(L.D + 'sec_fetched_res.pkl', 'wb'))
open('engine/reports/ideas100b_sec_fetched.txt', 'w').write('\n'.join(L.OUT) + '\n')
