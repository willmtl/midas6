"""SEC-data ideas that are not plain cross-sectional factors (2026-12-26):
  new_ideas_2026-12-25.md: 55 insider share pledging (DEF 14A) avoid filter, 56 MSTR mNAV switch, 73 BDC NAV discount,
                           98 semiconductor inventory days -> SMH
  new_ideas_2026-12-26.md: 23 bottom-up Nasdaq-100 earnings growth (shares-overlay gate), 68 fundamentally weighted Nasdaq-100
Nasdaq-100 proxy: top 100 by market cap among CIKs whose CURRENT SEC listing is Nasdaq (company_tickers_exchange.parquet;
survivorship + exchange-switch bias, financials not removed). Frames not point-in-time (45/90-day lag).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/sec_macro.py"""
import sys, json; sys.path.insert(0, 'engine/experiments/ideas100b'); sys.path.insert(0, 'engine/experiments/ideas100')
import numpy as np, pandas as pd
import sec_lib as L
from sec_lib import say
import h as HH

P = L.panel(); M = P.months; U = L.univ(P, 1000)
START = '2012-01'
sn = lambda df, col='val', stale=7: L.snap(df, col, M, stale)
ISm = M < pd.Period('2024-01', 'M')
tk = L.tickers().set_index('ticker').cik


def mser(s):                                   # daily price -> next-month return on M
    s = s.dropna(); m = s.groupby(s.index.to_period('M')).last()
    return (m.shift(-1) / m - 1).reindex(M)


def rep(lbl, r, start=START):
    r = r[(r.index >= pd.Period(start, 'M'))].dropna()
    a, i, o = L.st(r), L.st(r[r.index < pd.Period('2024-01', 'M')]), L.st(r[r.index >= pd.Period('2024-01', 'M')])
    d = L.st(r.drop(r.nlargest(10).index))
    say(f"   {lbl:52s} CAGR/Sharpe/DD all {a[0]:6.1f} {a[1]:5.2f} {a[2]:6.1f} | IS {i[0]:6.1f} {i[1]:5.2f} {i[2]:6.1f} | OOS {o[0]:6.1f} {o[1]:5.2f} {o[2]:6.1f} | ex best 10 months {d[0]:6.1f} {d[1]:5.2f}")


def split(lbl, x, on):                         # next-month return when on vs off, IS / OOS
    z = pd.DataFrame({'x': x, 'on': on}).dropna(); z = z[z.index >= pd.Period(START, 'M')]
    for nm, zz in (('IS<2024', z[z.index < pd.Period('2024-01', 'M')]), ('OOS 2024+', z[z.index >= pd.Period('2024-01', 'M')])):
        g = zz.groupby('on').x.agg(['size', 'mean', 'median'])
        say(f"   {lbl} {nm}: " + " | ".join(f"{'on' if k else 'off'} n {int(v['size'])} mean {v['mean']*100:+.2f}% med {v['median']*100:+.2f}%" for k, v in g.iterrows()))


R = {}
# ---------------------------------------------------------------- 25-55 pledging
say('\n== 55 (12-25) insider share pledging as an avoid filter: company filed a DEF 14A mentioning share pledging in the past 12 months')
pl = pd.read_parquet(L.X + 'def14a_pledge.parquet').dropna(subset=['cik'])
pl['cik'] = pl.cik.astype('int64'); pl['m'] = pl.file_date.dt.to_period('M')
for nm, sub in (('any pledge mention', pl), ("'shares pledged' phrase only", pl[pl['query'] == 'shares pledged'])):
    ev = sub.drop_duplicates(['cik', 'm']).assign(v=1.0).pivot_table(index='m', columns='cik', values='v')
    ev = ev.reindex(pd.period_range('2009-01', M.max(), freq='M')).reindex(columns=P.r1.columns)
    flag = ev.fillna(0).rolling(12, min_periods=1).max().reindex(M).gt(0)
    say(f"  {nm}: {flag.where(U).sum(1)[M >= pd.Period(START, 'M')].mean():.0f} flagged names / month in the top 1000")
    R['55 pledging ' + nm] = L.avoid(f'pledging ({nm})', P, flag, U, start=START)
say('  caveat: full-text hits include anti-pledging policy language; hit counts ~230-310 filers a year (search result cap)')

# ---------------------------------------------------------------- 25-56 MSTR mNAV
say('\n== 56 (12-25) MSTR mNAV switch: hold MSTR next month when market cap / (BTC held x BTC price) <= threshold, else BTC')
j = json.load(open(L.X + 'companyfacts/CIK0001050446.json'))
b = pd.DataFrame(j['facts']['us-gaap']['CryptoAssetNumberOfUnits']['units']['Bitcoin'])
b['end'] = pd.to_datetime(b.end); b = b.drop_duplicates('end').sort_values('end')
b['avail'] = b.end + pd.to_timedelta(np.where(b.end.dt.month == 12, 90, 45), 'D')
say('  BTC held (XBRL, quarter ends): ' + ', '.join(f"{e.date()} {v:,.0f}" for e, v in zip(b.end, b.val)))
k = pd.read_parquet(C := L.C + 'crypto/kl_spot_BTCUSDT.parquet')
say(f"  BTC file columns {list(k.columns)[:8]} index {type(k.index).__name__}")
if not isinstance(k.index, pd.DatetimeIndex):
    tc = [c for c in k.columns if 'time' in c.lower() or c.lower() in ('date', 'ts', 'open_time')][0]
    k.index = pd.to_datetime(k[tc], unit='ms' if np.issubdtype(k[tc].dtype, np.number) else None)
btc = k['close' if 'close' in k else 'c'].astype(float); btc.index = btc.index.tz_localize(None) if btc.index.tz is not None else btc.index
btc = btc.groupby(btc.index.normalize()).last()
mm = 1050446
held = pd.Series(b.val.values, b.avail.values).sort_index()
me_dates = P.me.values
hv = held.reindex(held.index.union(me_dates)).ffill().reindex(me_dates); hv.index = M
bpx = btc.reindex(btc.index.union(me_dates)).ffill().reindex(me_dates); bpx.index = M
# MSTR has two share classes, so the cover-page share frame is empty: use weighted basic shares (frames), split-robust via
# unadjusted/adjusted close at the period end, carried by total return (as panel()); printed for a sanity check.
ws = pd.read_parquet(L.X + 'frames/WeightedAverageNumberOfSharesOutstandingBasic.parquet')
ws = ws[(ws.cik == mm) & (ws.period.str.len() == 8)].sort_values('end').drop_duplicates('end', keep='last')
ad, cd = P.adj[mm], P.cl[mm]
adjd, cld = L.build_daily()[0], L.build_daily()[1]
adjd.index = pd.to_datetime(adjd.index); cld.index = pd.to_datetime(cld.index)
a_, c_ = adjd[str(mm)].ffill(), cld[str(mm)].ffill()
# frames hold the latest filed value: some pre-split periods are restated to post-split (10:1, Aug 2024) units, some not;
# MSTR never had > 60M pre-split shares, so put everything in post-split units and multiply by the split-adjusted close
ws['u'] = np.where(ws.val < 60e6, ws.val * 10, ws.val)
ws['avail'] = ws.end + pd.Timedelta(days=45); ws['q'] = ws.end.dt.to_period('M')
umm = L.snap(ws, 'u', M, stale=8)[mm]
mcap_m = umm * ad
say('  MSTR market cap ($B) by quarter-end month: ' + ', '.join(f"{m} {v/1e9:.0f}" for m, v in mcap_m.dropna().items() if m.month in (3, 6, 9, 12)))
mnav = mcap_m / (hv * bpx)
say('  mNAV by month-end: ' + ', '.join(f"{m} {v:.2f}" for m, v in mnav.dropna().items()))
rb, rm = mser(btc), P.r1[mm]
for th in (1.25, 1.5, 2.0):
    on = mnav.le(th)
    sw = rm.where(on, rb).where(mnav.notna())
    say(f"  threshold {th}: MSTR months {int(on.sum())} of {int(mnav.notna().sum())}")
    rep(f'switch (mNAV <= {th}: MSTR, else BTC)', sw, '2023-01')
rep('BTC buy and hold (same months)', rb.where(mnav.notna()), '2023-01'); rep('MSTR buy and hold (same months)', rm.where(mnav.notna()), '2023-01')
split('MSTR minus BTC next month, mNAV <= 1.5', (rm - rb).where(mnav.notna()), mnav.le(1.5).where(mnav.notna()))

# ---------------------------------------------------------------- 25-73 BDC NAV discount
say('\n== 73 (12-25) BDC NAV discount: price / latest NAV per share (frame NetAssetValuePerShare, 45/90-day lag); deepest-discount quintile')
nav = L.inst('NetAssetValuePerShare')
NAV = sn(nav, stale=6)
ok = NAV.notna() & (NAV > 0) & P.cl.notna() & P.dv.ge(1e6) & P.cl.ge(3)
pn = (P.cl / NAV).where(ok)
say(f"  names with NAV + price per year-end: {ok.sum(1).groupby(M.year).last().to_dict()}")
say(f"  median price/NAV by year-end: { {y: round(v, 2) for y, v in pn.median(1).groupby(M.year).last().items()} }")
R['73 BDC NAV discount'] = L.xs('lowest price/NAV quintile vs EW of NAV reporters', P, -pn, ok, start='2014-01')
L.xs('  variant: lowest price/NAV tercile', P, -pn, ok, q=1 / 3, start='2014-01')
rep('EW NAV reporters', P.r1.where(ok).mean(1), '2014-01')
biz = HH.px('BIZD')
if biz is not None: rep('BIZD buy and hold', mser(biz), '2014-01')

# ---------------------------------------------------------------- 25-98 semiconductor inventory days
say('\n== 98 (12-25) semiconductor inventory days: aggregate inventory / quarterly cost of revenue x 91 for 20 large semis; '
    'falling -> hold SMH next month, else cash')
SEMI = ['NVDA', 'AMD', 'INTC', 'TXN', 'QCOM', 'AVGO', 'MU', 'ADI', 'MCHP', 'NXPI', 'ON', 'AMAT', 'LRCX', 'KLAC', 'MRVL', 'MPWR', 'SWKS', 'QRVO', 'TER', 'ENTG']
cs = [tk[t] for t in SEMI if t in tk.index]
inv = L.inst('InventoryNet'); cg = L.qser(['CostOfRevenue', 'CostOfGoodsAndServicesSold'])
d = L.combine(inv[inv.cik.isin(cs)], cg[cg.cik.isin(cs)], names=['i', 'c'])
d = d[d.c > 0]
d['cq'] = d.q.dt.asfreq('Q')                    # calendar quarter of the fiscal quarter end
g = d.groupby('cq').agg(i=('i', 'sum'), c=('c', 'sum'), n=('cik', 'nunique'), avail=('avail', 'max'))
g = g[g.n >= 12]
g['doi'] = g.i / g.c * 91
say('  aggregate DOI by quarter: ' + ', '.join(f"{q} {v:.0f}" for q, v in g.doi.items()))
g['fall'] = g.doi < g.doi.shift(1)
g['peak'] = g.fall & (g.doi.shift(1) >= g.doi.rolling(8, min_periods=4).max().shift(1))   # falling right after an 8-quarter high
g['after_peak'] = g.fall & (g.doi.shift(1).rolling(3).max() >= g.doi.rolling(8, min_periods=4).max().shift(1))
sm = mser(HH.px('SMH'))
avm = pd.to_datetime(g.avail).dt.to_period('M')
for col in ('fall', 'after_peak'):
    s = pd.Series(g[col].astype(float).values, avm.values).groupby(level=0).last()
    s = s.reindex(pd.period_range(s.index.min(), M.max(), freq='M')).ffill(limit=4).reindex(M)
    say(f"  {col}: on {s[M >= pd.Period(START, 'M')].mean():.0%} of months")
    rep(f'SMH when DOI {col}, else cash', sm.where(s.eq(1), 0.0).where(s.notna() & sm.notna()))
    split(f'SMH next month by DOI {col}', sm, s.eq(1).where(s.notna()))
    R['98 semis DOI ' + col] = s
rep('SMH buy and hold', sm)

# ---------------------------------------------------------------- Nasdaq-100 proxy
ex = pd.read_parquet(L.X + 'company_tickers_exchange.parquet')
nas = set(ex[ex.exchange == 'Nasdaq'].cik.astype('int64'))
cols = [c for c in P.mcap.columns if c in nas]
mc = P.mcap[cols].where(P.cl[cols].ge(1))
NDX = mc.rank(axis=1, ascending=False).le(100).reindex(columns=P.r1.columns).fillna(False).astype(bool)
qm = mser(HH.px('QQQ'))
cw = (P.r1.where(NDX) * P.mcap.where(NDX)).sum(1) / P.mcap.where(NDX & P.r1.notna()).sum(1)
say('\n== Nasdaq-100 proxy (top 100 market cap, current Nasdaq listing): monthly tracking vs QQQ')
z = pd.DataFrame({'p': cw, 'q': qm}).dropna(); z = z[z.index >= pd.Period(START, 'M')]
say(f"   corr {z.corr().iloc[0, 1]:.3f}, mean diff {(z.p - z.q).mean()*100:+.2f}%/mo, tracking error {(z.p - z.q).std()*np.sqrt(12)*100:.1f}%/yr")
rep('cap-weighted proxy', cw); rep('QQQ', qm)

# ---------------------------------------------------------------- 26-23 bottom-up earnings growth
say('\n== 23 (12-26) bottom-up Nasdaq-100 earnings growth: sum of members\' latest-quarter net income vs the same quarter a year '
    'earlier (members with both); rising (vs 3 months earlier) -> more shares')
ni = L.lagq(L.qser('NetIncomeLoss'), 4)
NI, NIp = sn(ni, 'val', 5), sn(ni, 'prev', 5)
both = NDX & NI.notna() & NIp.notna()
s1, s0 = NI.where(both).sum(1), NIp.where(both).sum(1)
gr = (s1 / s0 - 1).where(s0 > 0)
rise = (gr > gr.shift(3)).where(gr.notna() & gr.shift(3).notna())
pos = (gr > 0).where(gr.notna())
say('   growth by quarter-end month: ' + ', '.join(f"{m} {v*100:+.0f}%" for m, v in gr.items() if m.month in (2, 5, 8, 11) and m >= pd.Period(START, 'M')))
say(f"   rising on {rise[M >= pd.Period(START, 'M')].mean():.0%} of months, positive on {pos[M >= pd.Period(START, 'M')].mean():.0%}")
for nm, s in (('rising', rise), ('positive', pos)):
    split(f'QQQ next month by growth {nm}', qm, s)
    rep(f'QQQ when growth {nm}, else cash', qm.where(s.eq(1), 0.0).where(s.notna()))
R['23 rise'] = rise; R['23 pos'] = pos

# ---------------------------------------------------------------- 26-68 fundamentally weighted Nasdaq-100
say('\n== 68 (12-26) fundamentally weighted Nasdaq-100 proxy: weights by TTM revenue / by TTM operating cash flow (>0) '
    'instead of market cap, monthly, 10 bp per side on turnover')
REVT = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet']
fund = {'revenue': sn(L.ttm(REVT, 'max')), 'operating cash flow': sn(L.ttm('NetCashProvidedByUsedInOperatingActivities'))}
W = {'cap': P.mcap.where(NDX)}
for k, v in fund.items():
    W[k] = v.where(NDX & (v > 0))
for k, w in W.items():
    w = w.where(P.r1.notna() | (P.r1.index == M[-1])[:, None])
    w = w.div(w.sum(1), axis=0)
    to = w.fillna(0).diff().abs().sum(1) / 2
    r = (w * P.r1).sum(1, min_count=1) - to * 0.002
    rep(f'Nasdaq-100 proxy {k}-weighted', r)
    R['68 ' + k] = r
for k in fund:
    x = (R['68 ' + k] - R['68 cap']).dropna(); x = x[x.index >= pd.Period(START, 'M')]
    say(f"   {k} minus cap weight: all {x.mean()*100:+.2f}%/mo t {x.mean()/x.std()*len(x)**.5:+.1f} | IS {x[x.index < pd.Period('2024-01','M')].mean()*100:+.2f} "
        f"| OOS {x[x.index >= pd.Period('2024-01','M')].mean()*100:+.2f} | ex best 10 months {x.drop(x.nlargest(10).index).mean()*100:+.2f}")

import pickle
pickle.dump(R, open(L.D + 'sec_macro_res.pkl', 'wb'))
open('engine/reports/ideas100b_sec_macro.txt', 'w').write('\n'.join(L.OUT) + '\n')
