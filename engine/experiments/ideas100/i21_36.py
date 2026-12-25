"""Ideas 21-36 of the 100-ideas batch (macro and liquidity gates), 2026-12-25.
Monthly/quarterly FRED series are shifted to their release lag before use (no vintage data: shortcut, revisions leak a
little). Stack gates via h.gates(); buy-only ETF ideas scored alone vs buy-and-hold and as a 25% sleeve from the stack."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
from h import *
def rel(s, days):                       # value dated d becomes known at d + days
    s = s.copy(); s.index = s.index + pd.Timedelta(days=days); return s
def alone(nm, r, on):                   # r: asset daily return; on: bool known at close (lagged here)
    o = lag(on.astype(float)).fillna(0); x = o * r.reindex(IDX).fillna(0) + (1 - o) * TB - o.diff().abs().fillna(0) * .001
    row(f'{nm} timed (in {o.mean():.0%})', x); row(f'{nm} buy-and-hold', r.reindex(IDX).fillna(0)); sleeve(f'{nm} timed sleeve', x, pd.Series(1.0, IDX), .25)
ret = lambda t: px(t).pct_change()
head('21-36 macro gates'); base()

# 21 economic surprise index: (actual - estimate) / expanding std per type, sign-flipped where higher = weaker growth
ev = pd.read_parquet(C + 'econ/us_events_2020_2026.parquet').dropna(subset=['actual', 'estimate'])
ev = ev[ev.type.map(ev.type.value_counts()) >= 100].copy(); ev['d'] = pd.to_datetime(ev.date).dt.normalize(); ev = ev.sort_values('d')
ev['s'] = ev.actual - ev.estimate
ev['z'] = ev.groupby('type').s.transform(lambda s: s / s.expanding(10).std().shift(1)).clip(-3, 3)
bad = ev.type.str.contains('Jobless|Unemployment|Inventor|Stocks Change|Stock Change', regex=True)
ev.loc[bad, 'z'] *= -1
for hl in (10, 30):
    si = ev.groupby('d').z.sum().reindex(pd.date_range('2020-01-01', IDX[-1])).fillna(0).ewm(halflife=hl).mean()
    tails(f'21 surprise index hl{hl}', si); gates(f'21 surprise index hl{hl} > 0', si > 0)
infl = ev[ev.type.str.contains('Inflation|Price Index|PPI|PCE', regex=True)]
si = infl.groupby('d').z.sum().reindex(pd.date_range('2020-01-01', IDX[-1])).fillna(0).ewm(halflife=30).mean()
tails('21b inflation surprise hl30', si); gates('21b inflation surprise hl30 < 0', si < 0)

# 23 recession probability + Sahm rule (realtime Sahm known ~5 weeks after month start; recession prob ~2 months)
sahm = rel(fred('SAHMREALTIME'), 36); rp = rel(fred('RECPROUSM156N'), 62)
OUT.append(f"  Sahm >= 0.5 known months in sample: {list((sahm['2020':] >= .5).loc[lambda s: s].index.strftime('%Y-%m'))}")
gates('23 Sahm realtime < 0.5', sahm < .5); gates('23 recession prob < 10%', rp < 10); gates('23 Sahm < 0.3', sahm < .3)
# 24 senior loan officer C&I tightening (quarter start dated, released ~5 weeks into the quarter)
sl = rel(fred('DRTSCILM'), 38); tails('24 SLOOS tightening', sl); gates('24 SLOOS net tightening < 0 (easing)', sl < 0); gates('24 SLOOS tightening < 20', sl < 20)
# 25 bank reserves (Wednesday level, out Thursday 16:30)
rs = rel(fred('WRESBAL'), 1); c4 = rs.pct_change(4)
tails('25 reserves 4w change', c4); gates('25 reserves 4w change > 0', c4 > 0); gates('25 reserves 4w change > -2%', c4 > -.02)
# 26 discount window primary credit spike
pc = rel(fred('WLCFLPCL'), 1); gates('26 primary credit < 3x 52w median', pc < 3 * pc.rolling(52, min_periods=20).median())
# 27 term premium (Kim-Wright 10y, FRED THREEFYTP10, a proxy for ACM; ACM xls not fetched)
tp = rel(fred('THREEFYTP10'), 1); d20 = tp.diff(20)
tails('27 term premium 20d change', d20); gates('27 term premium 20d change < 0', d20 < 0); gates('27 term premium 20d change < +0.25', d20 < .25)
# 33 FX volatility: 20d realized vol of USDJPY and EURUSD vs its trailing 1y 80th percentile
for s in ('DEXJPUS', 'DEXUSEU'):
    fx = rel(fred(s), 1); rv = np.log(fx).diff().rolling(20).std() * 252 ** .5
    tails(f'33 {s} 20d vol', rv); gates(f'33 {s} 20d vol < 1y p80', rv < rv.rolling(250).quantile(.8))
# 36 stock-bond correlation sign
q, t = ret('QQQ'), ret('TLT'); cr = q.rolling(60).corr(t)
tails('36 QQQ-TLT 60d corr', cr); gates('36 QQQ-TLT 60d corr < 0', cr < 0)

head('28/29/34 buy-only ETF timing (alone vs buy-and-hold; timed 25% sleeve from the stack)'); base()
lu = rel(fred('WPU081'), 45); alone('28 ITB when lumber PPI 3m momentum > 0', ret('ITB'), lu.pct_change(3) > 0)
alone('28b ITB when lumber PPI 3m momentum < 0', ret('ITB'), lu.pct_change(3) < 0)
b = pd.read_parquet(C + 'econ/BDRY_eod.parquet'); b = b.set_index(pd.to_datetime(b.date)).adjusted_close.astype(float)
alone('29 EEM when BDRY 20d momentum > 0', ret('EEM'), b.pct_change(20) > 0); alone('29 EEM when BDRY 60d momentum > 0', ret('EEM'), b.pct_change(60) > 0)
kx = rel(fred('XTEXVA01KRM667S'), 33); yy = kx.pct_change(12)
alone('34 SMH when Korea exports yoy > 0', ret('SMH'), yy > 0); alone('34 SMH when Korea exports yoy accelerating', ret('SMH'), yy.diff() > 0)

head('31 UNG around EIA natural-gas storage (Thursday 10:30)')
u = ret('UNG'); g = ev[ev.type == 'EIA Natural Gas Stocks Change'].set_index('d').z  # z sign-flipped: + = smaller build (bullish)
for k, nm in ((0, 'report day'), (1, 'next day'), (3, 'next 3 days')):
    f = (1 + u).rolling(max(k, 1)).apply(np.prod, raw=True).shift(-max(k, 1) + (0 if k == 0 else 1) - (0 if k == 0 else 0)) - 1
    f = u if k == 0 else ((1 + u.shift(-1)).rolling(k).apply(np.prod, raw=True).shift(-k + 1) - 1)
    f = f.reindex(g.index).dropna(); gg = g.reindex(f.index)
    OUT.append(f'  UNG {nm}: bullish surprise med {f[gg > 0].median()*100:5.2f} n {int((gg > 0).sum())} | bearish med {f[gg < 0].median()*100:5.2f} | IS bull {f[gg > 0][:"2023"].median()*100:5.2f} OOS bull {f[gg > 0]["2024":].median()*100:5.2f}')
th = u[u.index.weekday == 3]; ot = u[u.index.weekday != 3]
OUT.append(f'  UNG Thursday abs move med {th.abs().median()*100:.2f} vs other days {ot.abs().median()*100:.2f}')
save('ideas100_21_36', 'Ideas 21-36: macro and liquidity gates', 'VERDICT')
