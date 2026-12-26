"""SEC-fundamentals cross-sectional ideas on the 31 cached XBRL frame tags (2026-12-26), long-only legs vs an equal-weight
universe (sec_lib.xs / avoid). Universe: top 1000 (or 500) CIKs by 60-day median dollar volume, price >= $5, current SEC ticker
list (survivorship bias), frames not point-in-time (45/90-day lag, restatement bias).
  new_ideas_2026-12-25.md: 59 Beneish M-score, 60 R&D-capitalised value, 61 quality minus junk, 62 asset growth,
                           63 net-net, 64 acquirer's multiple
  new_ideas_2026-12-26.md: 56 operating leverage, 57 tax-rate drop, 59 interest coverage x rising 10-year, 60 DSO jump,
                           62 gross-margin stability, 63 R&D jump, 64 net operating assets, 65 cash-based operating profitability
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/sec_factors.py"""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
import numpy as np, pandas as pd
import sec_lib as L
from sec_lib import say

P = L.panel(); M = P.months
U = L.univ(P, 1000); U5 = L.univ(P, 500)
say('universe (top 1000 by $ volume, price >= 5, market cap known): names per year-end',
    U.sum(1).groupby(M.year).last().to_dict())
START = '2012-01'
sn = lambda df, col='val', stale=7: L.snap(df, col, M, stale)

REVT = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet']
rev, cogs = L.ttm(REVT, 'max'), L.ttm(['CostOfRevenue', 'CostOfGoodsAndServicesSold'])
gp0 = L.ttm('GrossProfit')
x = L.combine(rev, cogs, names=['r', 'c']); x['val'] = x.r - x.c
gp = pd.concat([gp0, x[~x.set_index(['cik', 'q']).index.isin(gp0.set_index(['cik', 'q']).index)][['cik', 'q', 'val', 'avail']]])
oi, ni, cfo = L.ttm('OperatingIncomeLoss'), L.ttm('NetIncomeLoss'), L.ttm('NetCashProvidedByUsedInOperatingActivities')
rd, sga = L.ttm('ResearchAndDevelopmentExpense'), L.ttm('SellingGeneralAndAdministrativeExpense')
da, intx, tax = L.ttm(['DepreciationDepletionAndAmortization', 'DepreciationAndAmortization']), L.ttm('InterestExpense'), L.ttm('IncomeTaxExpenseBenefit')
div, buy = L.ttm(['PaymentsOfDividends', 'PaymentsOfDividendsCommonStock']), L.ttm('PaymentsForRepurchaseOfCommonStock')
at, ca, lt, cl = L.inst('Assets'), L.inst('AssetsCurrent'), L.inst('Liabilities'), L.inst('LiabilitiesCurrent')
eq, cash, debt = L.inst('StockholdersEquity'), L.inst('CashAndCashEquivalentsAtCarryingValue'), L.inst(['LongTermDebt', 'LongTermDebtNoncurrent'])
ar, inv, ppe = L.inst('AccountsReceivableNetCurrent'), L.inst('InventoryNet'), L.inst('PropertyPlantAndEquipmentNet')


def ratio(a, b, na='a', nb='b', f=lambda d: d.a / d.b, opt=()):
    d = L.combine(a, b, names=[na, nb], opt=opt); d['val'] = f(d); return d


def yoy(df, k=4):
    d = L.lagq(df, k); d['val'] = d.val / d.prev - 1
    return d[d.prev > 0]


R = {}
# ---------------------------------------------------------------- 25-62 asset growth
say('\n== 62 (12-25) asset growth, low leg (Cooper, Gulen and Schill 2008): total assets / 4 quarters ago - 1, lowest quintile')
ag = sn(yoy(at))
R['62 asset growth'] = L.xs('asset growth lowest quintile, top 1000', P, ag, U, top=False, start=START)
L.xs('  variant: lowest decile', P, ag, U, q=.1, top=False, start=START)

# ---------------------------------------------------------------- 25-64 acquirer's multiple
say("\n== 64 (12-25) acquirer's multiple: EV / EBIT (operating income TTM > 0), cheapest quintile, top 500, monthly")
ebit = sn(oi)
ev = P.mcap + sn(debt).fillna(0) - sn(cash).fillna(0)
am = (ev / ebit).where((ebit > 0) & (ev > 0))
R["64 acquirer's multiple"] = L.xs("acquirer's multiple cheapest quintile, top 500", P, -am, U5, start=START)
L.xs("  variant: top 1000", P, -am, U, start=START)

# ---------------------------------------------------------------- 25-60 R&D-capitalised value
say('\n== 60 (12-25) R&D-capitalised value: (book + 5-year straight-line capitalised R&D) / market cap vs plain book / market')
rdc = rd[['cik', 'q', 'val', 'avail']].copy()
parts = [rdc.assign(val=rdc.val * 1.0)]
for k, wgt in ((1, .8), (2, .6), (3, .4), (4, .2)):
    p = rdc.copy(); p['q'] = p.q + 12 * k; p['val'] = p.val * wgt; parts.append(p.drop(columns='avail'))
cap = parts[0][['cik', 'q', 'val', 'avail']]
for p in parts[1:]:
    cap = cap.merge(p.rename(columns={'val': 'v2'}), on=['cik', 'q'], how='left'); cap['val'] = cap.val + cap.v2.fillna(0); cap = cap.drop(columns='v2')
bk = sn(eq); rdcap = sn(cap)
bm = (bk / P.mcap).where(bk > 0)
bmr = ((bk + rdcap.fillna(0)) / P.mcap).where(bk + rdcap.fillna(0) > 0)
R['60 R&D-capitalised value'] = L.xs('book+capitalised R&D / market cap, top quintile', P, bmr, U, start=START)
L.xs('  control: plain book / market, top quintile', P, bm, U, start=START)
L.xs('  variant: R&D spenders only (capitalised R&D > 0)', P, bmr.where(rdcap > 0), U, start=START)

# ---------------------------------------------------------------- 25-61 quality minus junk
say('\n== 61 (12-25) quality minus junk (Asness, Frazzini, Pedersen): profitability + growth + safety + payout, top 500')
AT, EQ = sn(at), sn(eq)
GP, NI, CFO, REV = sn(gp), sn(ni), sn(cfo), sn(rev)
z = lambda s: s.where(U5).rank(axis=1, pct=True)
prof = pd.concat([z(GP / AT), z((NI / EQ).where(EQ > 0)), z(NI / AT), z(CFO / AT), z(GP / REV), z(-(NI - CFO) / AT)]).groupby(level=0).mean()
gp12, ni12, cfo12, at12 = (sn(L.lagq(d, 12).assign(val=lambda x: x.val - x.prev)) for d in (gp, ni, cfo, at))
at_l12 = sn(L.lagq(at, 12).assign(val=lambda x: x.prev))
grow = pd.concat([z(gp12 / at_l12), z(ni12 / at_l12), z(cfo12 / at_l12)]).groupby(level=0).mean()
vol = P.rd.rolling(252, min_periods=150).std()
vol = vol.groupby(vol.index.to_period('M')).last().reindex(M)
safe = pd.concat([z(-sn(lt) / AT), z(-vol)]).groupby(level=0).mean()
iss = (P.mcap / P.mcap.shift(12)) / (P.adj / P.adj.shift(12))               # share count change, split-robust
pay = pd.concat([z(-iss), z((sn(div).fillna(0) + sn(buy).fillna(0)) / AT)]).groupby(level=0).mean()
qmj = pd.concat([prof, grow, safe, pay]).groupby(level=0).mean()
cnt = pd.concat([prof.notna(), grow.notna(), safe.notna(), pay.notna()]).groupby(level=0).sum()
qmj = qmj.where(cnt >= 3)
R['61 quality minus junk'] = L.xs('quality minus junk top quintile, top 500', P, qmj, U5, start=START)
L.xs('  variant: profitability block only', P, prof, U5, start=START)

# ---------------------------------------------------------------- 25-63 net-net
say('\n== 63 (12-25) net-net: market cap < current assets - total liabilities, market cap >= $50M, price >= $1, top 3000 by $ volume')
U3 = L.univ(P, 3000, minpx=1.0, mincap=50e6)
ncav = sn(ratio(ca, lt, f=lambda d: d.a - d.b))
nn = (ncav / P.mcap).where(ncav > 0)
flag = (nn.gt(1.0) & U3).fillna(False).astype(bool)
say(f"  net-net names per month: mean {flag.sum(1)[M >= pd.Period(START, 'M')].mean():.1f}, max {flag.sum(1).max()}")
R['63 net-net'] = L.avoid('net-net names (read the flagged line as the long leg)', P, flag, U3, start=START)
ev_ = flag.stack(); ev_ = ev_[ev_.fillna(False).astype(bool)]
names = pd.read_parquet(L.X + 'company_tickers.parquet').drop_duplicates('cik').set_index('cik').ticker
per = pd.DataFrame({'ticker': names.reindex(ev_.index.get_level_values(1)).values, 'month': ev_.index.get_level_values(0).astype(str),
                    'next_month': P.r1.stack().reindex(ev_.index).values})
g = per.groupby('ticker').agg(months=('month', 'size'), first=('month', 'min'), last=('month', 'max'),
                              avg_next_month=('next_month', 'mean')).sort_values('months', ascending=False)
say('  per name (top 25 by months held):'); say(g.head(25).round(3).to_string())

# ---------------------------------------------------------------- 25-59 Beneish M-score
say('\n== 59 (12-25) Beneish M-score > -1.78 as an avoid filter (TTM flows, instants vs 4 quarters earlier)')
B = L.combine(rev, at, ni, cfo, ar, ca, ppe, cl, cogs, sga, da, debt, names=['s', 'ta', 'ni', 'cfo', 'ar', 'ca', 'ppe', 'cl', 'cogs', 'sga', 'dep', 'ltd'],
              opt=('ca', 'ppe', 'cl', 'cogs', 'sga', 'dep', 'ltd'))
Bp = B.copy(); Bp['q'] = Bp.q + 12
B = B.merge(Bp.drop(columns='avail'), on=['cik', 'q'], suffixes=('', '_p'))
one = lambda s: s.replace([np.inf, -np.inf], np.nan).fillna(1.0).clip(0, 10)
gm, gmp = (B.s - B.cogs) / B.s, (B.s_p - B.cogs_p) / B.s_p
B['val'] = (-4.84 + .92 * one((B.ar / B.s) / (B.ar_p / B.s_p)) + .528 * one(gmp / gm)
            + .404 * one((1 - (B.ca + B.ppe) / B.ta) / (1 - (B.ca_p + B.ppe_p) / B.ta_p)) + .892 * one(B.s / B.s_p)
            + .115 * one((B.dep_p / (B.dep_p + B.ppe_p)) / (B.dep / (B.dep + B.ppe))) - .172 * one((B.sga / B.s) / (B.sga_p / B.s_p))
            + 4.679 * ((B.ni - B.cfo) / B.ta).clip(-1, 1) - .327 * one(((B.cl + B.ltd.fillna(0)) / B.ta) / ((B.cl_p + B.ltd_p.fillna(0)) / B.ta_p)))
B = B[(B.s > 0) & (B.s_p > 0) & (B.ta > 0)]
mscore = sn(B, stale=12)
say(f"  M-score coverage in universe: {(mscore.notna() & U).sum(1)[M >= pd.Period(START, 'M')].mean():.0f} names/month")
R['59 Beneish'] = L.avoid('Beneish M-score > -1.78', P, mscore.gt(-1.78) & mscore.notna(), U & mscore.notna(), start=START)

# ---------------------------------------------------------------- 26-56 operating leverage
say('\n== 56 (12-26) operating leverage: %chg EBIT / %chg revenue over 8 quarters (EBIT > 0 both ends, revenue up > 5%), '
    'top quintile only while aggregate revenue growth is rising')
d = L.combine(oi, rev, names=['e', 's'])
d = d.merge(d.assign(q=d.q + 24)[['cik', 'q', 'e', 's']], on=['cik', 'q'], suffixes=('', '_p'))
d = d[(d.e > 0) & (d.e_p > 0) & (d.s / d.s_p - 1 > .05)]
d['val'] = (d.e / d.e_p - 1) / (d.s / d.s_p - 1)
dol = sn(d)
REVl = sn(L.lagq(rev, 4).assign(val=lambda x: x.prev))
both = U & REV.notna() & REVl.notna() & (REVl > 0)
aggg = REV.where(both).sum(1) / REVl.where(both).sum(1) - 1
rising = aggg > aggg.shift(3)
say(f"  aggregate revenue growth rising on {rising[M >= pd.Period(START, 'M')].mean():.0%} of months")
R['56 operating leverage'] = L.xs('operating leverage top quintile, every month', P, dol, U, start=START)
L.xs('  gated: top quintile only in months with aggregate revenue growth rising', P, dol.where(rising.values[:, None] & dol.notna()), U, start=START)

# ---------------------------------------------------------------- 26-57 effective tax rate drop
say('\n== 57 (12-26) effective tax rate drop: single-quarter tax / pretax (net income + tax) down 5+ points vs the prior 4-quarter mean')
tq, nq = L.qser('IncomeTaxExpenseBenefit'), L.qser('NetIncomeLoss')
d = L.combine(tq, nq, names=['t', 'n']); d['pre'] = d.t + d.n
d['etr'] = (d.t / d.pre).where(d.pre > 0).clip(-.2, .6)
w = d.pivot(index='q', columns='cik', values='etr'); w = w.reindex(pd.period_range(w.index.min(), w.index.max(), freq='M'))
m4 = pd.concat([w.shift(3 * k) for k in range(1, 5)]).groupby(level=0).mean()
c4 = pd.concat([w.shift(3 * k).notna() for k in range(1, 5)]).groupby(level=0).sum()
drop = (m4 - w).where(c4 >= 3)
dd = drop.stack().rename('val').reset_index().rename(columns={'level_0': 'q'}).merge(d[['cik', 'q', 'avail']], on=['cik', 'q'])
dr = L.snap(dd, 'val', M, stale=3)
R['57 tax-rate drop'] = L.avoid('effective tax rate down >= 5 points', P, dr.ge(.05), U & dr.notna(), start=START)

# ---------------------------------------------------------------- 26-59 interest coverage x rising 10-year
say('\n== 59 (12-26) interest coverage: EBIT / interest expense < 3 as an avoid filter while the 10-year yield is up over 6 months')
y10 = pd.read_csv('engine/.cache/fred/DGS10.csv', index_col=0, parse_dates=True).iloc[:, 0]
y10 = pd.to_numeric(y10, errors='coerce').dropna(); y10 = y10.groupby(y10.index.to_period('M')).last().reindex(M).ffill()
up6 = (y10 - y10.shift(6)) > 0
say(f"  10-year up over 6 months on {up6[M >= pd.Period(START, 'M')].mean():.0%} of months")
cov = sn(ratio(oi, intx, f=lambda d: (d.a / d.b).where(d.b > 0)))
low = cov.lt(3) & cov.notna()
R['59 interest coverage'] = L.avoid('coverage < 3, rising-10-year months only', P, low & up6.values[:, None], (U & cov.notna()) & up6.values[:, None], start=START)
L.avoid('  control: coverage < 3, all months', P, low, U & cov.notna(), start=START)

# ---------------------------------------------------------------- 26-60 DSO jump
say('\n== 60 (12-26) days-sales-outstanding jump: receivables growth minus revenue growth (year over year) > 20 points, avoid')
d = L.combine(yoy(ar), yoy(rev), names=['a', 's']); d['val'] = d.a - d.s
dso = sn(d)
R['60 DSO jump'] = L.avoid('receivables growth - revenue growth > 20 points', P, dso.gt(.2), U & dso.notna(), start=START)

# ---------------------------------------------------------------- 26-62 gross-margin stability
say('\n== 62 (12-26) gross-margin stability: lowest standard deviation of quarterly gross margin over 12 quarters (8+ present)')
gq = L.qser('GrossProfit'); sq = L.qser(REVT, 'max')
d = L.combine(gq, sq, names=['g', 's']); d['gm'] = (d.g / d.s).where(d.s > 0)
d = d[(d.gm > -1) & (d.gm < 1)]
w = d.pivot(index='q', columns='cik', values='gm'); w = w.reindex(pd.period_range(w.index.min(), w.index.max(), freq='M'))
stk = np.stack([w.shift(3 * k).to_numpy() for k in range(12)])
cnt = np.isfinite(stk).sum(0)
sd = pd.DataFrame(np.where(cnt >= 8, np.nanstd(stk, 0), np.nan), w.index, w.columns)
dd = sd.stack().rename('val').reset_index().rename(columns={'level_0': 'q'}).merge(d[['cik', 'q', 'avail']], on=['cik', 'q'])
gms = sn(dd)
R['62 gross-margin stability'] = L.xs('gross-margin stability: lowest 12-quarter std quintile', P, -gms, U, start=START)

# ---------------------------------------------------------------- 26-63 R&D jump
say('\n== 63 (12-26) R&D jump (Eberhart, Maxwell, Siddique 2004): TTM R&D up > 5% year over year and R&D / assets > 5%; long the flagged names')
d = L.combine(yoy(rd), at, rd, names=['g', 'ta', 'r']); d['val'] = ((d.g > .05) & (d.r / d.ta > .05)).astype(float)
d['val'] = d.val.where((d.ta > 0) & (d.r > 0))
rj = sn(d)
R['63 R&D jump'] = L.avoid('R&D jump names, as a long leg (flagged line)', P, rj.eq(1), U & rj.notna(), start=START)

# ---------------------------------------------------------------- 26-64 net operating assets
say('\n== 64 (12-26) net operating assets (Hirshleifer et al. 2004): ((assets - cash) - (assets - debt - equity)) / lagged assets; low leg')
d = L.combine(at, cash, debt, eq, names=['ta', 'c', 'dbt', 'e'], opt=('c', 'dbt'))
d = d.fillna({'c': 0, 'dbt': 0})
d['noa'] = (d.ta - d.c) - (d.ta - d.dbt - d.e)
d = d.merge(d.assign(q=d.q + 12)[['cik', 'q', 'ta']].rename(columns={'ta': 'tap'}), on=['cik', 'q'])
d['val'] = d.noa / d.tap
noa = sn(d[d.tap > 0])
R['64 net operating assets'] = L.xs('net operating assets lowest quintile', P, noa, U, top=False, start=START)

# ---------------------------------------------------------------- 26-65 cash-based operating profitability
say('\n== 65 (12-26) cash-based operating profitability (Ball et al. 2016 proxy): (operating income + R&D - change in receivables'
    ' - change in inventory) / assets; top quintile')
arc, invc = (L.lagq(x_, 4).assign(val=lambda t: t.val - t.prev) for x_ in (ar, inv))
d = L.combine(oi, at, rd, arc, invc, names=['o', 'ta', 'r', 'dar', 'dinv'], opt=('r', 'dar', 'dinv'))
d['val'] = (d.o + d.r.fillna(0) - d.dar.fillna(0) - d.dinv.fillna(0)) / d.ta
cop = sn(d[d.ta > 0])
R['65 cash-based operating profitability'] = L.xs('cash-based operating profitability top quintile', P, cop, U, start=START)
L.xs('  control: operating income / assets top quintile', P, sn(ratio(oi, at)), U, start=START)

import pickle
pickle.dump({k: v for k, v in R.items()}, open(L.D + 'sec_factors_res.pkl', 'wb'))
open('engine/reports/ideas100b_sec_factors.txt', 'w').write('\n'.join(L.OUT) + '\n')
