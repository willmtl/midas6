"""Ideas 37-48 of the 100-ideas batch (calendar and event timing) + 22 GDPNow revisions (EODHD calendar), 2026-12-25.
Intraday from bars5m/QQQ (ET). Event studies report median / p10 / p90 and hit rate per half (IS <= 2023, OOS 2024+)."""
import sys, os; sys.path.insert(0, 'engine/experiments/ideas100')
from h import *
def ev(nm, r):                          # r: per-event return series indexed by date
    r = r.dropna()
    for half, x in (('IS', r[:'2023']), ('OOS', r['2024':])):
        if len(x): OUT.append(f'  {nm} {half}: n {len(x):4d} med {x.median()*100:6.2f} mean {x.mean()*100:6.2f} p10 {x.quantile(.1)*100:6.2f} p90 {x.quantile(.9)*100:6.2f} hit {(x > 0).mean()*100:4.0f}%')
    print(OUT[-1], flush=True)
def overlay(nm, r, w=1.0):              # intraday / overnight trade on margin over the full stack, 2bp round trip
    r = (r.astype(float) - .0002).groupby(level=0).sum().reindex(IDX).fillna(0); row(f'{nm} on margin x{w:g}', (RS + w * r).astype(float))
ret = lambda t: px(t).pct_change()
EC = pd.read_parquet(C + 'econ/us_events_2020_2026.parquet'); EC['d'] = pd.to_datetime(EC.date).dt.tz_localize('UTC').dt.tz_convert('America/New_York')
head('37-48 calendar and event timing (+22 GDPNow)'); base()

# 22 GDPNow updates: direction of the last 4 weeks of nowcast changes
g = EC[EC.type == 'Atlanta Fed GDPNow'].dropna(subset=['actual']).sort_values('d')
g = g.assign(day=g.d.dt.tz_localize(None).dt.normalize()).set_index('day').actual.astype(float)
g = g[~g.index.duplicated(keep='last')]; ch = g.diff().rolling('28D').sum()
OUT.append(f'  22 GDPNow updates {len(g)} from {g.index[0].date()}'); tails('22 GDPNow 4w revision', ch); gates('22 GDPNow 4w revision >= 0', ch >= 0)

# 37 quarter-end window dressing: top 100 by dollar volume, buy YTD losers at quarter's last close, hold 5 sessions
gf = sorted(glob.glob(C + 'grouped/20*.parquet')); gd = pd.DatetimeIndex([os.path.basename(f)[:10] for f in gf])
gd = gd[(gd >= '2019-12-01')]
G = {d: pd.read_parquet(f'{C}grouped/{d:%Y-%m-%d}.parquet').set_index('ticker') for d in gd}
gd = pd.DatetimeIndex([d for d in gd if len(G[d]) > 3000])
rows = []
for qe in pd.date_range('2020-03-31', '2026-09-30', freq='QE'):
    i = gd.searchsorted(qe, 'right') - 1
    if i + 5 >= len(gd): continue
    y0 = gd[gd.searchsorted(pd.Timestamp(qe.year - 1, 12, 31), 'right') - 1]
    d0, d5 = gd[i], gd[i + 5]
    dv = pd.concat([G[gd[j]].close * G[gd[j]].volume for j in range(i - 20, i)], axis=1).mean(axis=1)
    top = dv.nlargest(100).index
    ytd = (G[d0].close / G[y0].close).reindex(top).dropna()
    fwd = (G[d5].close / G[d0].close - 1).reindex(ytd.index).clip(-.4, .4)     # unadjusted: clip split jumps
    lo, hi = ytd.nsmallest(10).index, ytd.nlargest(10).index
    rows.append((d0, fwd[lo].mean() - fwd.mean(), fwd[hi].mean() - fwd.mean(), fwd[lo].mean()))
q = pd.DataFrame(rows, columns=['d', 'lo', 'hi', 'loraw']).set_index('d')
ev('37 YTD losers next 5d minus top-100', q.lo); ev('37 YTD winners next 5d minus top-100', q.hi); ev('37 YTD losers next 5d raw', q.loraw)

# 38 bank earnings kickoff: QQQ reaction on JPM report day -> stack gate next 20 sessions
e = pd.read_parquet(sorted(glob.glob(C + 'earnings/JPM_eps_2026122*.parquet'))[-1])
dc = [c for c in e.columns if 'date' in c.lower()][0]; jd = pd.to_datetime(e[dc]).dropna(); jd = jd[(jd >= '2020-01-01') & (jd <= px('QQQ').index[-1])]
qr = ret('QQQ'); rx = qr.reindex(qr.index[qr.index.searchsorted(jd)].unique())
sig = pd.Series(np.nan, IDX)
for d, v in rx.items():
    i = IDX.searchsorted(d)
    sig.iloc[i:i + 20] = v
OUT.append(f'  38 JPM report days {len(rx)}'); s = sig.fillna(0)
gates('38 QQQ up on JPM day (next 20 sessions)', s >= 0)

# 39 / 40 intraday QQQ from 5m bars
B = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(C + 'bars5m/QQQ/*.parquet')) if os.path.basename(f) >= '2020')
B.index = B.index.tz_convert('America/New_York'); B = B[(B.index.time >= pd.Timestamp('09:30').time()) & (B.index.time < pd.Timestamp('16:00').time())]
day = B.index.normalize().tz_localize(None)
def at(t, col='open'):
    x = B[B.index.strftime('%H:%M') == t][col]; x.index = x.index.normalize().tz_localize(None); return x
o930, o1130, o1300, o1400 = at('09:30'), at('11:30'), at('13:00'), at('14:00'); cl = B.groupby(day).close.last()
mt = o1130 / o930 - 1; dr = o1300 / o1130 - 1
ev('39 11:30-13:00 after morning down', dr[mt < 0]); ev('39 11:30-13:00 after morning up', dr[mt > 0])
ev('39 11:30-13:00 after morning down > 0.5%', dr[mt < -.005]); overlay('39 buy 11:30-13:00 after morning down > 0.5%', dr[mt < -.005])
fa = (cl / o1400 - 1); fri = fa[fa.index.weekday == 4]; ev('40 Friday 14:00-16:00', fri); ev('40 Mon-Thu 14:00-16:00', fa[fa.index.weekday < 4])
nxo = o930.shift(-1).reindex(cl.index); wkd = cl.index.weekday
ev('40 Friday close -> Monday open', (nxo / cl - 1)[wkd == 4]); ev('40 Fri 14:00 -> Mon open', (nxo / o1400.reindex(cl.index) - 1)[wkd == 4])
overlay('40 buy Fri 14:00 sell Mon open', (nxo / o1400.reindex(cl.index) - 1)[wkd == 4])

# 41 Fed communication days other than decisions: QQQ abs move vs other days
fc = EC[EC.type.str.contains('Minutes|Beige|Jackson|Testimony|Chair Powell|Chair Warsh', regex=True) & ~EC.type.str.contains('Decision|Press Conference')]
fd = pd.DatetimeIndex(fc.d.dt.tz_localize(None).dt.normalize().unique())
OUT.append('  41 types: ' + ', '.join(fc.type.value_counts().head(6).index))
a = qr.abs()['2020':]; ev('41 QQQ |move| on Fed-communication days', a[a.index.isin(fd)]); ev('41 QQQ |move| other days', a[~a.index.isin(fd)])
ev('41 QQQ next day return after Fed-communication day', qr.shift(-1)[qr.index.isin(fd)]['2020':])

# 42 MSCI review effective dates (last session of Feb/May/Aug/Nov): buy at close, sell next close
for tk in ('EWJ', 'EEM', 'EWT', 'INDA'):
    r = ret(tk)
    if r is None: continue
    me = r['2020':].groupby(r['2020':].index.to_period('M')).apply(lambda x: x.index[-1])
    ef = pd.DatetimeIndex([d for d in me if d.month in (2, 5, 8, 11)])
    ev(f'42 {tk} day after MSCI effective', r.shift(-1)[r.index.isin(ef)]); ev(f'42 {tk} effective day itself', r[r.index.isin(ef)])

# 44 / 45 IPO quiet-period end (day 25) and first anniversary (day 252), abnormal vs IWM
import engine.data as D
ip = pd.read_parquet(C + 'ipos_all.parquet')
ip = ip[(ip.security_type == 'CS') & ip.primary_exchange.isin(['XNAS', 'XNYS']) & (ip.currency_code == 'USD')]
p0 = ip.final_issue_price.fillna(ip.highest_offer_price); ip = ip[(p0 >= 4) & (p0 != 10)]
ip = ip.assign(ld=pd.to_datetime(ip.listing_date)).dropna(subset=['ld']); ip = ip[(ip.ld >= '2019-06-01') & (ip.ld <= '2025-11-30')].drop_duplicates('ticker')
iwm = px('IWM'); r25, r252 = {}, {}
for tk, ld in zip(ip.ticker, ip.ld):
    b = px(tk, None)
    if b is None: continue
    c = b['adj_close'].astype(float); c = c[c.index >= ld]
    if len(c) > 27 and b['close'].iloc[min(23, len(c) - 1)] >= 3:
        r25[c.index[26]] = c.iloc[26] / c.iloc[23] - 1 - (iwm.asof(c.index[26]) / iwm.asof(c.index[23]) - 1)
    if len(c) > 258:
        r252[c.index[257]] = c.iloc[257] / c.iloc[247] - 1 - (iwm.asof(c.index[257]) / iwm.asof(c.index[247]) - 1)
ev('44 IPO day 24 close -> day 26 close vs IWM', pd.Series(r25).sort_index()); ev('45 IPO day 247 -> 257 vs IWM', pd.Series(r252).sort_index())

# 48 IBIT weekend gap: buy Monday open after a gap down, exit when the Friday close trades or Friday close
b = px('IBIT', None); o, h, c_ = b['open'].astype(float), b['high'].astype(float), b['close'].astype(float)
res = []
for i in range(1, len(b)):
    if b.index[i].weekday() == 0 or (b.index[i] - b.index[i - 1]).days >= 3:
        fc_, op = c_.iloc[i - 1], o.iloc[i]
        if op >= fc_ * .99: continue
        j, ex = i, None
        while j < len(b) and (j == i or b.index[j].weekday() > 0):
            if h.iloc[j] >= fc_: ex = fc_; break
            j += 1
        ex = ex or c_.iloc[min(j, len(b)) - 1]; res.append((b.index[i], ex / op - 1, ex == fc_))
gp = pd.DataFrame(res, columns=['d', 'r', 'filled']).set_index('d')
ev('48 IBIT buy Monday open after gap down > 1%', gp.r); OUT.append(f'  48 gap filled within the week {gp.filled.mean()*100:.0f}% of {len(gp)}')
save('ideas100_37_48', 'Ideas 37-48: calendar and event timing (+22 GDPNow)', 'VERDICT')
