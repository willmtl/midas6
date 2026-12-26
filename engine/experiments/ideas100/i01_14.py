"""Ideas 1-14 (wheel and stack contract choice) of engine/reports/new_ideas_2026-12-25.md, 2026-12-25.
Weekly 7-day put cycles from puts.py (QQQ 15:50, others EOD), variants vs the fixed 0.20-delta QQQ put; stack-level
gates through h.gate(). Weekly blends with the stack use the stack's Friday-to-Friday return.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100/i01_14.py"""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
from puts import *
EQ = (1 + RS).cumprod()
Q = cycles('QQQ'); D = sorted(Q.date.unique())
SW = EQ.reindex(EQ.index.union(D)).ffill().reindex(D).pct_change().shift(-1)   # stack return over each put week
b20 = pick(Q)

def wst(nm, r):
    r = r.dropna(); e = (1 + r).cumprod(); y = len(r) / 52
    f = lambda x: (round(((1 + x).prod() ** (52 / len(x)) - 1) * 100, 2), round(x.mean() / x.std() * 52 ** .5, 2))
    t = f"{nm:44s} CAGR {f(r)[0]:6.2f} Shrp {f(r)[1]:5.2f} DD {(e / e.cummax() - 1).min() * 100:7.2f} | IS {f(r[:'2023'])} OOS {f(r['2024':])}"
    OUT.append(t); print(t, flush=True)

head('== weekly 0.20-delta QQQ put (reference) and stack, weekly'); wk('QQQ 0.20d put', b20); wst('stack weekly', SW)

# 1 open-interest wall
oi = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(f'{C}open_interest/QQQ/20*.parquet')))
oi = oi[oi.right == 'P']; oi['date'] = pd.to_datetime(oi.date); oi['expiration'] = pd.to_datetime(oi.expiration)
Q1 = Q.merge(oi[['date', 'expiration', 'strike', 'open_interest']], on=['date', 'expiration', 'strike'], how='left')
w = Q1[(Q1.delta.abs() >= .15) & (Q1.delta.abs() <= .25)].dropna(subset=['open_interest'])
wall = w.loc[w.groupby('date').open_interest.idxmax()][['date', 'strike']]
below = Q1.merge(wall, on='date', suffixes=('', '_w'))
below = below[below.strike < below.strike_w]
below = below.loc[below.groupby('date').strike.idxmax()].set_index('date')
head('== 1 open-interest wall strike'); wk('wall strike itself', w.loc[w.groupby('date').open_interest.idxmax()].set_index('date'))
wk('just below the wall', below); wk('0.20d same weeks', b20.loc[b20.index.intersection(below.index)])

# 2 smile-residual strike
def resid(g):
    x = np.log(g.strike / g.S); m = (g.delta.abs() > .05) & (g.delta.abs() < .5)
    if m.sum() < 5: return pd.Series(np.nan, g.index)
    c = np.polyfit(x[m], g.iv[m], 2); return g.iv - np.polyval(c, x)
Q['res'] = Q.groupby('date', group_keys=False).apply(resid)
head('== 2 smile-residual strike (richest vs quadratic fit, 0.15-0.25 delta)')
rich = pick(Q.dropna(subset=['res']), by='res'); wk('richest residual', rich)
Q['nres'] = -Q.res; wk('cheapest residual (control)', pick(Q.dropna(subset=['res']), by='nres'))

# 3 underlying rotation by volatility risk premium rank; 4/5 QQQ-vs-SPY skew / term selectors
TK = ['QQQ', 'SPY', 'IWM', 'SMH', 'GLD', 'TLT']
CY = {t: (Q if t == 'QQQ' else cycles(t, 'chain_eod')) for t in TK}
P = {t: pick(CY[t]) for t in TK}
def atm(t, c=None):
    c = CY[t] if c is None else c
    return c.loc[(c.delta.abs() - .5).abs().groupby(c.date).idxmin()].set_index('date').iv
def rv20(t):
    s = px(t); return np.log(s).diff().rolling(20).std() * 252 ** .5
VR = pd.DataFrame({t: atm(t) / rv20(t).reindex(atm(t).index) for t in TK})
R = pd.DataFrame({t: P[t].ret for t in TK}).reindex(D)
best = VR.reindex(D).idxmax(axis=1)
rot = pd.Series([R.loc[d, best[d]] if isinstance(best[d], str) else R.loc[d, 'QQQ'] for d in D], D)
head('== 3 rotation by implied/realized rank')
for t in TK: wk(f'{t} 0.20d put', P[t])
wk('top implied/realized each week', pd.DataFrame({'ret': rot, 'S': 1, 'ST': 1, 'strike': 0}))
OUT.append('  picks: ' + best.value_counts().to_string().replace('\n', ', '))
for d_ in (.25, .5):
    pass
sk = {t: CY[t].loc[(CY[t].delta.abs() - .25).abs().groupby(CY[t].date).idxmin()].set_index('date').iv - atm(t) for t in ('QQQ', 'SPY')}
ds = (sk['QQQ'] - sk['SPY']).reindex(D)
M = {t: cycles(t, 'chain_1550' if t == 'QQQ' else 'chain_eod', 25, 35) for t in ('QQQ', 'SPY')}
term = {t: atm(t, M[t]) - atm(t) for t in ('QQQ', 'SPY')}             # 30d minus 7d ATM IV (contango > 0)
dt = (term['QQQ'] - term['SPY']).reindex(D)
for nm, sig in (('4 skew', ds), ('5 term slope', dt)):
    head(f'== {nm} selector: sell QQQ put when QQQ minus SPY above its IS median, else SPY')
    thr = sig[:'2023'].median()
    ch = pd.Series(np.where(sig > thr, R.QQQ, R.SPY), D)
    wk(f'{nm} selector', pd.DataFrame({'ret': ch, 'S': 1, 'ST': 1, 'strike': 0}).dropna())
    q = pd.qcut(sig.rank(method='first'), 3, labels=['low', 'mid', 'high'])
    for half, sl in (('IS', slice(None, '2023')), ('OOS', slice('2024', None))):
        g = (R.QQQ - R.SPY)[sl].groupby(q[sl], observed=True)
        OUT.append(f'  {half} QQQ-minus-SPY put return by {nm} tercile: ' + '  '.join(f'{k} med {v.median()*100:5.2f} p10 {v.quantile(.1)*100:5.2f}' for k, v in g)); print(OUT[-1])

# 6 SMH sleeve, 7 IBIT
head('== 6 SMH wheel sleeve 25% beside the QQQ put / the stack (weekly)')
dn = R.QQQ < 0
OUT.append(f"  corr QQQ/SMH put all weeks {R.QQQ.corr(R.SMH):.2f}, QQQ-loss weeks {R.QQQ[dn].corr(R.SMH[dn]):.2f}; 2022 SMH {R.SMH['2022'].sum()*100:.1f}% vs QQQ {R.QQQ['2022'].sum()*100:.1f}%; 2025-04 SMH {R.SMH['2025-04'].sum()*100:.1f}% QQQ {R.QQQ['2025-04'].sum()*100:.1f}%")
wst('QQQ put 100%', R.QQQ); wst('QQQ put 75% + SMH put 25%', .75 * R.QQQ + .25 * R.SMH)
wst('stack', SW); wst('stack 75% + SMH put 25%', .75 * SW + .25 * R.SMH.fillna(0)); wst('stack 100% + SMH put 25% (margin)', SW + .25 * R.SMH.fillna(0))

head('== 6b SMH sleeve gated (margin, 25%): only when SMH > 200d / SMH implied/realized > 1 / QQQ 20d vol below 1y median')
sm = px('SMH'); g200 = (sm > sm.rolling(200).mean()).reindex(D)
gv = (VR.SMH > 1).reindex(D)
rvq = np.log(px('QQQ')).diff().rolling(20).std(); gq = (rvq < rvq.rolling(252).median()).reindex(D)
for nm, g in (('SMH > 200d', g200), ('SMH implied/realized > 1', gv), ('QQQ calm vol', gq), ('SMH > 200d and implied/realized > 1', g200 & gv)):
    wst(f'stack + SMH put 25% if {nm}', SW + .25 * R.SMH.where(g.fillna(False).astype(bool), 0).fillna(0))

x6 = SW + .25 * R.SMH.where(g200.fillna(False).astype(bool), 0).fillna(0)
d6 = (x6 - SW).dropna()
OUT.append('  SMH>200d sleeve add per year %: ' + ' '.join(f"{y}:{v*100:+.1f}" for y, v in d6.groupby(d6.index.year).sum().items())
           + f" | worst 5 weeks of the add: {', '.join(f'{k:%Y-%m-%d} {v*100:.1f}' for k, v in d6.nsmallest(5).items())}")
xs = x6.dropna(); OUT.append(f"  drop top 5 weeks Sharpe: with sleeve {xs.drop(xs.nlargest(5).index).pipe(lambda z: z.mean()/z.std()*52**.5):.2f} vs stack {SW.dropna().drop(SW.dropna().nlargest(5).index).pipe(lambda z: z.mean()/z.std()*52**.5):.2f}")
wst('stack x1.07 (same added risk, no SMH)', SW * 1.07)
head('== 7 IBIT 0.20d weekly put, per month (no averages)')
try:
    I = pick(cycles('IBIT')); wk('IBIT 0.20d', I)
    OUT.append('  ' + ' '.join(f"{k:%Y-%m}:{v*100:+.1f}" for k, v in I.ret.groupby(I.index.to_period('M')).sum().to_timestamp().items()))
except Exception as e: OUT.append(f'  IBIT failed: {e}')

# 8 NDX / XND: tax only (pre-tax P&L = QQQ x ~41)
head('== 8 index puts (NDX/XND) vs QQQ: after-tax, same pre-tax P&L')
for nm, tx in (('QQQ short-term 37% fed', .37), ('NDX 60/40 (0.6*20%+0.4*37%)', .6 * .2 + .4 * .37)):
    wst(f'stack after tax at {nm}', SW * (1 - tx))

# 9 delta-hedged put (hedge at daily closes with entry IV)
head('== 9 delta-hedged weekly put (daily close hedge, entry IV)')
S_ = px('QQQ', 'close'); hp = []
for d, r_ in b20.iterrows():
    p = S_[d:r_.expiration]
    if len(p) < 2: hp.append(np.nan); continue
    T = np.maximum((r_.expiration - p.index[:-1]).days.values, .5) / 365
    dl = bsp(p.values[:-1], r_.strike, T, r_.iv, 0)[1]
    hp.append(r_.ret + (-(-dl) * 0 + dl * np.diff(p.values)).sum() * -1 / r_.strike)  # short put delta = -dl; hedge = short dl shares... sign below
b20h = b20.copy(); b20h['ret'] = hp
wk('naked 0.20d', b20); wk('delta-hedged 0.20d', b20h.dropna(subset=['ret']))

# 10/11 SPY / SMH monthly 2/8% put spread instead of QQQ (first Friday each month, held to expiry, beta-sized)
head('== 10/11 monthly 2%/8% put spread on QQQ vs SPY / SMH (beta-sized to QQQ, held to expiry)')
def spread(t, c):
    c = c[c.date == c.groupby(c.date.dt.to_period('M')).date.transform('min')]
    out = {}
    for d, g in c.groupby('date'):
        S0 = g.S.iloc[0]; l = g.iloc[(g.strike - .98 * S0).abs().argmin()]; s = g.iloc[(g.strike - .92 * S0).abs().argmin()]
        out[d] = (-(l.mid - s.mid) + max(l.strike - l.ST, 0) - max(s.strike - s.ST, 0)) / S0
    return pd.Series(out)
M['SMH'] = cycles('SMH', 'chain_eod', 25, 35)
rq = np.log(px('QQQ')).diff()
SP = {}
for t in ('QQQ', 'SPY', 'SMH'):
    b = 1.0 if t == 'QQQ' else (rq.cov(np.log(px(t)).diff()) / np.log(px(t)).diff().var())  # QQQ beta to t
    SP[t] = spread(t, M[t]) * b
    OUT.append(f"  {t} x{b:.2f}: mean/mo {SP[t].mean()*100:6.3f}%  calm mo (QQQ>-3%) med {SP[t][SP[t]<=0].median()*100:6.3f}  payoff 2022 {SP[t]['2022'].sum()*100:6.2f}  2025-04 {SP[t]['2025-04'].sum()*100 if len(SP[t]['2025-04']) else 0:6.2f}  worst-QQQ-month payoffs top5 {SP[t].nlargest(5).round(4).to_dict()}"); print(OUT[-1])
mo = EQ.resample('ME').last().pct_change()
for t in ('SPY', 'SMH'):
    x = mo.add((SP[t] - SP['QQQ']).resample('ME').sum() * 4, fill_value=0).dropna()  # live spread runs 4x take profit; x4 notional shortcut
    e = (1 + x).cumprod(); OUT.append(f"  stack with {t} spread instead of QQQ (x4 notional, monthly): CAGR {(e.iloc[-1]**(12/len(x))-1)*100:.2f} Shrp {x.mean()/x.std()*12**.5:.2f} DD {(e/e.cummax()-1).min()*100:.2f}; stack monthly Shrp {mo.mean()/mo.std()*12**.5:.2f}"); print(OUT[-1])

# 12 spot-up / vol-up gate, 13 VRP seasonality
head('== 12 spot-up / vol-up warning (QQQ up and VXN up): skip / halve 5 sessions')
vxn = fred('VXNCLS'); qc = px('QQQ')
su = ((qc.pct_change() > 0) & (vxn.reindex(qc.index).diff() > 0)).astype(float)
off = su.rolling(5).max().fillna(0) > 0
OUT.append(f'  fires {int(su["2020-03":].sum())} days; gate off {off["2020-03":].mean()*100:.0f}% of days')
base(); gate('spot-up/vol-up 5d', ~off); gate('spot-up/vol-up 5d', ~off, .5); tails('spot-up/vol-up day', su, 5)
gate('spot-up/vol-up 1d only', su == 0, .5)
head('== 13 QQQ volatility risk premium seasonality (7d ATM IV minus next-week realized), by month and earnings phase')
a7 = atm('QQQ'); rr = np.log(S_).diff()
rvn = pd.Series({d: rr[d:].iloc[1:6].std() * 252 ** .5 for d in a7.index})
vrp = (a7 - rvn).dropna()
ph = pd.Series(np.select([vrp.index.month.isin([1, 4, 7, 10]) & (vrp.index.day > 10), vrp.index.month.isin([2, 5, 8, 11]) & (vrp.index.day < 10)], ['in', 'in'], 'out'), vrp.index)
for half, sl in (('IS', slice(None, '2023')), ('OOS', slice('2024', None))):
    v = vrp[sl]; OUT.append(f'  {half} by month med: ' + ' '.join(f'{m}:{x*100:+.1f}' for m, x in v.groupby(v.index.month).median().items()))
    OUT.append(f'  {half} by earnings phase med: ' + ' '.join(f'{k}:{x*100:+.2f}' for k, x in v.groupby(ph[sl]).median().items()))
isv = vrp[:'2023'].groupby(vrp[:'2023'].index.month).median()
good = pd.Series(qc.index.month.map(lambda m: isv.get(m, 0) > isv.median()), qc.index)
gate('VRP season: IS-rich months full, else half', good, .5)
# 14 portfolio margin sizing (measurement)
head('== 14 portfolio margin vs Reg-T: largest size with no margin call (stack scaled k x; PM requirement ~15% of QQQ notional)')
for k in (1, 1.5, 2, 2.5, 3, 4):
    e = (1 + k * RS).cumprod(); w5 = (e.pct_change(5)).min()
    cush = [(nm, round(((1 + k * RS[a:b]).prod() - 1) * 100, 1)) for nm, a, b in (('2020-03', '2020-03-02', '2020-03-23'), ('2022', '2022-01-01', '2022-12-31'), ('2025-04', '2025-03-25', '2025-04-21'))]
    OUT.append(f'  k {k}: worst 5d {w5*100:6.1f}%  windows {cush}  PM req ~{k*15:.0f}% of equity, Reg-T cash-secured needs {k*100:.0f}%'); print(OUT[-1])

# follow-ups: wall vs delta-matched / placebo, stack splices (stack weekly + variant minus 0.20d put)
head('== 1b open-interest wall: delta-matched controls, random-wall placebo, stack splice')
for d_ in (.15, .17, .18): wk(f'fixed {d_} delta', pick(Q, d_))
w2 = Q[(Q.delta.abs() >= .15) & (Q.delta.abs() <= .25)]; ps = []
for i in range(200):
    rp = w2.groupby('date').sample(1, random_state=i)[['date', 'strike']]
    b = Q.merge(rp, on='date', suffixes=('', '_w')); b = b[b.strike < b.strike_w]; b = b.loc[b.groupby('date').strike.idxmax()]
    ps.append(b.ret.mean() / b.ret.std() * 52 ** .5)
OUT.append(f'  random-wall placebo Sharpe: median {np.median(ps):.2f}, 90th {np.percentile(ps, 90):.2f}, 99th {np.percentile(ps, 99):.2f}; real wall {below.ret.mean() / below.ret.std() * 52 ** .5:.2f}')
wst('stack weekly', SW); wst('stack splice: just below the wall', SW + (below.ret - b20.ret).reindex(D).fillna(0))
wst('stack splice: fixed 0.17 delta', SW + (pick(Q, .17).ret - b20.ret).reindex(D).fillna(0))
head('== 3b rotation gated: leave QQQ only when another ETF ratio beats QQQ by x (x picked on IS)')
for x in (1.0, 1.2, 1.4, 1.6):
    vq = VR.reindex(D)
    alt = vq.drop(columns='QQQ').idxmax(axis=1); am = vq.drop(columns='QQQ').max(axis=1)
    rr_ = pd.Series([R.loc[d, alt[d]] if (isinstance(alt[d], str) and am[d] > x * vq.loc[d, 'QQQ']) else R.loc[d, 'QQQ'] for d in D], D)
    wst(f'rotation x{x}', rr_); wst(f'stack splice rotation x{x}', SW + (rr_ - R.QQQ).fillna(0))
save('ideas100_01_14', 'Ideas 1-14: wheel and stack contract choice', open('/tmp/v.txt').read() if __import__('os').path.exists('/tmp/v.txt') else 'see report')
