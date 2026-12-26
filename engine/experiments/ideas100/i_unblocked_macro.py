"""Blocked ideas 65, 69, 74, 77, 82, 94, 97, 100 of the 100-ideas batch, unblocked by the 2026-12-26 free-data fetch.
Same harness as the other batches (h.py: sleeve funded from the live stack while active, margin-free; gates; tails).
Release lags: DTS next day; EIA weekly (week ending Friday) +5 days; ports month-end +20 days; ICI monthly +30 days;
TIC month-end +50 days; CPI on its release day (08:30, before the open)."""
import sys, os; sys.path.insert(0, 'engine/experiments/ideas100')
from h import *
ret = lambda t: px(t).pct_change()
def at(s, days):                                     # value usable from date + days
    s = s.copy(); s.index = pd.to_datetime(s.index) + pd.Timedelta(days=days); return s
def lead(nm, R, on, w=(.15, .3)):                    # on: 0/1 known at the previous close (lagged here)
    a = lag(on.astype(float)).fillna(0)
    OUT.append(f'  {nm}: active {a.mean() * 100:.0f}% of days'); print(OUT[-1])
    row(f'{nm} alone (bills when off)', a * R.reindex(IDX).fillna(0) + (1 - a) * TB)
    for x in w: sleeve(nm, R, a, x)
def ev(nm, r):
    r = r.dropna()
    for half, x in (('IS', r[:'2023']), ('OOS', r['2024':])):
        if len(x): OUT.append(f'  {nm} {half}: n {len(x):4d} med {x.median()*100:6.2f} mean {x.mean()*100:6.2f} p10 {x.quantile(.1)*100:6.2f} p90 {x.quantile(.9)*100:6.2f} hit {(x > 0).mean()*100:4.0f}%'); print(OUT[-1])
fwd = lambda t, n: (px(t).shift(-n) / px(t) - 1)
K = 'engine/.cache/'
head('Unblocked macro ideas (free data fetched 2026-12-26)'); base()

# 69 tax-refund season: individual EFT refunds, 5-day sum vs its trailing year
d = pd.read_parquet(K + 'treasury/dts_deposits_withdrawals.parquet')
rf = d[d.transaction_catg.isin(['IRS Tax Refunds Individual (EFT)', 'Taxes - Individual Tax Refunds (EFT)'])]
rf = rf.groupby(pd.to_datetime(rf.record_date)).transaction_today_amt.sum().astype(float)
r5 = rf.rolling(5).sum(); hot = at(r5 > r5.rolling(250).quantile(.8), 1)
for tk in ('IWM', 'ARKK', 'XRT'): lead(f'69 heavy refund weeks -> {tk}', ret(tk), hot)
for tk in ('IWM', 'XRT'): ev(f'69 {tk} next 10d after heavy-refund day', fwd(tk, 10).reindex(lag(hot.astype(float)).pipe(lambda s: s[s > 0]).index))

# 100 TIC: net foreign purchases of Treasuries turning up -> TLT next month
t = pd.read_parquet(K + 'treasury/tic_monthly.parquet'); OUT.append('  100 TIC series: ' + ', '.join(sorted(t.series.unique())[:12])); print(OUT[-1])
tn = t[(t.series.str.contains('treas', case=False)) & (t.series.str.contains('net', case=False)) & (t.country_code.astype(str).str.contains('99996|TOTAL|Grand', case=False, regex=True) | t.country.astype(str).str.contains('Grand Total|Total', case=False))]
tn = tn.groupby('month').value.sum().astype(float); tn.index = pd.to_datetime(tn.index.astype(str)) + pd.offsets.MonthEnd(0)
up = tn.rolling(3).mean().diff() > 0
lead('100 TIC foreign buying turning up (3m) -> TLT', ret('TLT'), at(up, 50)); lead('100 TIC net purchases > 0 -> IEF', ret('IEF'), at(tn > 0, 50))

# 74 port imports: loaded imports LA + LB yoy rising -> XRT
pt = pd.read_parquet(K + 'ports/port_teu_monthly.parquet'); li = pt[pt.series.str.contains('loaded', case=False) & pt.series.str.contains('import', case=False)]
li = li.groupby('month').teu.sum().astype(float); li.index = pd.to_datetime(li.index.astype(str)) + pd.offsets.MonthEnd(0)
yo = li.pct_change(12); lead('74 port loaded imports yoy > 0 -> XRT', ret('XRT'), at(yo > 0, 20)); lead('74 port imports yoy rising (3m) -> XRT', ret('XRT'), at(yo.diff(3) > 0, 20))

# 82 gasoline product supplied (4-week avg yoy) -> XLY and refiners (CRAK if cached, else VLO)
e = pd.read_parquet(K + 'eia/eia_weekly.parquet'); g = e[e.series == 'WGFUPUS2'].set_index('date').value.astype(float); g.index = pd.to_datetime(g.index)
gy = g.rolling(4).mean().pct_change(52)
for tk in ('XLY', 'VLO', 'MPC'): lead(f'82 gasoline demand 4w yoy > 0 -> {tk}', ret(tk), at(gy > 0, 5))
lead('82 gasoline demand 4w yoy rising -> XLY', ret('XLY'), at(gy.diff(4) > 0, 5))

# 94 ICI flows: monthly equity outflow streak as a dip gate (QQQ sleeve), monthly because weekly is gappy
f = pd.read_parquet(K + 'ici/ici_flows.parquet'); f = f[(f.freq.astype(str).str.startswith('m')) & (f.fund == 'combined')]
OUT.append('  94 series: ' + ', '.join(sorted(f.series.unique()))); print(OUT[-1])
eq = f[f.series.str.contains('equity', case=False) & ~f.series.str.contains('world', case=False)].groupby('date').value.sum().astype(float)
eq.index = pd.to_datetime(eq.index) + pd.offsets.MonthEnd(0)
st2 = (eq < 0).rolling(2).sum() == 2
lead('94 ICI domestic equity outflows 2 months -> QQQ', ret('QQQ'), at(st2, 30)); gates('94 ICI equity inflow month', at(eq > 0, 30).reindex(IDX, method='ffill').fillna(True))

# 97 CPI surprise (headline and core vs consensus; components have no consensus) -> XHB, VNQ, XRT next 5 days
EC = pd.read_parquet(K + 'econ/us_events_2020_2026.parquet')
for typ in ('Inflation Rate', 'Core Inflation Rate'):
    c = EC[(EC.type == typ) & (EC.comparison.astype(str).str.lower().str.contains('mom'))].dropna(subset=['actual', 'estimate']) if 'comparison' in EC else EC[EC.type == typ]
    if not len(c): c = EC[EC.type == typ].dropna(subset=['actual', 'estimate'])
    c = c.assign(d=pd.to_datetime(c.date).dt.tz_localize(None).dt.normalize()).drop_duplicates('d').set_index('d')
    sp = c.actual.astype(float) - c.estimate.astype(float)
    for tk in ('XHB', 'VNQ', 'XRT', 'QQQ'):
        f5 = (px(tk).shift(-4) / px(tk).shift(1) - 1).reindex(sp.index)          # open-ish: prior close to 4 sessions later
        ev(f'97 {typ} below consensus -> {tk} 5d', f5[sp < 0]); ev(f'97 {typ} above consensus -> {tk} 5d', f5[sp > 0])

# 65 Dogs of the Dow: 10 highest trailing-12m yields among members at the last close of each year, equal weight, vs DIA
mem = pd.read_parquet(K + 'dow/dow_membership.parquet'); mem['date'] = pd.to_datetime(mem.date)
def divs(tk):
    fs = sorted(glob.glob(f'{K}dividends/{tk}_*.parquet'))
    if not fs: return None
    x = pd.read_parquet(fs[-1]); return x.assign(d=pd.to_datetime(x.ex_dividend_date)).set_index('d').cash_amount.astype(float).sort_index() if len(x) else None
yr = []
for y in range(2019, 2026):
    d0 = pd.Timestamp(f'{y}-12-31'); m = mem[mem.date <= d0]; m = m[m.date == m.date.max()].ticker.unique()
    yl = {}
    for tk in m:
        p, dv = px(tk, 'close'), divs(tk)
        if p is None or dv is None or p[:d0].empty: continue
        yl[tk] = dv[d0 - pd.Timedelta(days=365):d0].sum() / p[:d0].iloc[-1]
    dogs = pd.Series(yl).nlargest(10).index
    def tr(tk):
        a = px(tk); a = a[(a.index > d0) & (a.index <= pd.Timestamp(f'{y + 1}-12-31'))]
        return a.iloc[-1] / px(tk)[:d0].iloc[-1] - 1 if len(a) else np.nan
    yr.append((y + 1, np.nanmean([tr(t) for t in dogs]), tr('DIA'), len(yl)))
yd = pd.DataFrame(yr, columns=['year', 'dogs', 'DIA', 'members_with_data']).set_index('year')
OUT.append('  65 Dogs of the Dow total return by year:\n' + (yd * [100, 100, 1]).round(2).to_string()); print(OUT[-1])

# 77 QQQ option volume spike (chain_eod 16:15 volume, known the next day) vs next-week put P&L (puts.py cycles)
import puts as P
v = P.load('QQQ', 'chain_eod'); v['date'] = pd.to_datetime(v.date).dt.normalize()
vol = v.groupby('date').volume.sum().astype(float); cs = v[v.right == 'C'].groupby('date').volume.sum() / vol
z = (np.log(vol) - np.log(vol).rolling(60).mean()) / np.log(vol).rolling(60).std()
cy = P.pick(P.cycles('QQQ', 'chain_1550'))
for nm, s in (('volume z', z), ('call share', cs)):
    x = s.shift(1).reindex(cy.index); q = pd.qcut(x.rank(method='first'), 3, labels=['low', 'mid', 'high'])
    for half, sl in (('IS', slice(None, '2023')), ('OOS', slice('2024', None))):
        g = cy.ret[sl].groupby(q[sl], observed=True)
        OUT.append(f'  77 {nm} tercile -> weekly put ret {half}: ' + '  '.join(f'{k}: n {len(r)} med {r.median()*100:.2f} p5 {r.quantile(.05)*100:.2f} worst {r.min()*100:.2f}' for k, r in g)); print(OUT[-1])
save('ideas100_unblocked_macro', 'Blocked ideas 65, 69, 74, 77, 82, 94, 97, 100 after the free-data fetch', 'VERDICT')
