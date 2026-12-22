# Sharpe 3 goal (user 2026-12-22): the two most robust low-correlation streams of the old Sharpe-3 search (backend/sharpe3.py:
# MR K5 above200 = ETF mean reversion, BTC 20d trend) on top of the new mix (stack + 4%-day sleeve + 30% shell shorts, fee 20%).
# Overlays charged margin interest on their full weight (T-bill + 1.5%, conservative). Weights picked on IS 2020-23 only.
import itertools
import engine.data as D_
_b = D_.bars; D_.bars = lambda tk, start="2019-01-01", end=None: _b(tk, start, end or "2026-12-20")   # shortcut: EODHD 402 (quota), bars pinned to the 2026-12-20 cache
from engine.experiments import auditor_scan as A
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
G = pd.read_csv('engine/.cache/stack_cal_fill.csv', index_col=0, parse_dates=True)
df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
SH = A.book(clean, 2015, fee=0.20)[0].pct_change().reindex(sess).fillna(0)
Rs, Ns = sleeve(T[T.entry == 'pullback10'], 5)
mr = (D_.fred('DTB3') / 100).reindex(sess).ffill().fillna(0) / 252 + 0.015 / 252
ns = {}; s3 = open('sharpe3.py').read(); exec(s3[:s3.index('S = {}')], ns)   # ETF basket, sleeve(), up200 (yfinance)
MR = ns['sleeve'](ns['C'], 5, ns['up200'])[0].reindex(sess).fillna(0)
btc = ns['yf'].download("BTC-USD", start="2017-01-01", progress=False, auto_adjust=True)["Close"].squeeze()
bt_ = btc.pct_change().where((btc > btc.shift(20)).shift(fill_value=False), 0)
BTC = (1 + bt_.fillna(0)).cumprod().reindex(sess, method="ffill").pct_change().fillna(0)   # weekends compounded into the next session
P = sess >= '2020-03-01'; IS, OOS = P & (sess < '2024-01-01'), sess >= '2024-01-01'
sh = lambda r: r.mean() / r.std() * 252 ** .5
cg = lambda r: ((1 + r).prod() ** (252 / len(r)) - 1) * 100
dd = lambda r: ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100
fmt = lambda r: f"{cg(r):5.1f}/{sh(r):4.2f}/{dd(r):5.1f}"
print(f"MR K5 above200 all {fmt(MR[P])}  BTC 20d all {fmt(BTC[P])}")
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 fill 0.50', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0); base = .7 * ((1 - .3 * Ns) * sr + .3 * Rs) + .3 * SH
    print(f"\n{nm[5:]} + sleeve + shells 30%: all {fmt(base[P])}  IS {fmt(base[IS])}  OOS {fmt(base[OOS])}   corr MR {base[P].corr(MR[P]):.2f} BTC {base[P].corr(BTC[P]):.2f}")
    mix = lambda a, b: base + a * MR + b * BTC - (a + b) * mr
    res = sorted(((sh(mix(a, b)[IS]), (a, b)) for a, b in itertools.product((0, .2, .4, .6, .8, 1.0), (0, .05, .1, .15, .2, .3))), reverse=True)
    for _, (a, b) in res[:3] + [(0, (.6, .15))]:
        r = mix(a, b); x = r[P]
        yr = x.groupby(x.index.year).apply(sh)
        print(f"  MR {a} BTC {b}: all {fmt(x)}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}  w/o best 10 days {sh(x.drop(x.nlargest(10).index)):.2f}  by yr " + ' '.join(f"{v:.1f}" for v in yr))

# 2024 is the weak year (Sharpe ~1, low-VIX grind up). Overlay g x QQQ while QQQ > 200d (prior day), margin-charged; g picked on IS.
qr = q.pct_change().reindex(sess).fillna(0); QT = qr.where((q > q.rolling(200).mean()).reindex(sess, method='ffill').shift(1).fillna(False).astype(bool), 0)
print(f"\nQQQ>200d long alone: all {fmt(QT[P])}")
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0); base = .7 * ((1 - .3 * Ns) * sr + .3 * Rs) + .3 * SH
    print(f"{nm[5:]}: corr {base[P].corr(QT[P]):.2f}")
    for g in (0.1, 0.2, 0.3, 0.5):
        r = base + g * QT - g * mr; x = r[P]
        print(f"  QQQ>200d {g}: all {fmt(x)}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))

# Best pieces together: sleeve slots 12% calm / 3% when QQQ < 200d (stack_regime_alloc.py IS pick) + BTC 0.1, shells 30%.
dn = (q / q.rolling(200).mean() < 1).reindex(sess, method='ffill').shift(1).fillna(False).values.astype(bool); S5 = np.where(dn, .03, .12) * 5
print("\nslot 12%/3% by QQQ 200d + BTC 0.1")
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 fill 0.50', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    for b in (0, .1):
        r = .7 * ((1 - S5 * Ns) * sr + S5 * Rs) + .3 * SH + b * BTC - b * mr; x = r[P]
        print(f"  {nm[5:]:28s} BTC {b}: all {fmt(x)}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}  w/o best 10 {sh(x.drop(x.nlargest(10).index)):.2f}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))

# New-stream search (user chose "New strategy search", 2026-12-22): the survivorship-corrected flagship small-cap book
# (engine/.cache/flagship_daily.csv, backend/regime6.py) on top of the best mix; weight f picked on IS, margin-charged.
FL = pd.read_csv('engine/.cache/flagship_daily.csv', index_col=0, parse_dates=True).iloc[:, 0].reindex(sess).fillna(0)
print(f"\nflagship alone: all {fmt(FL[P])}  IS {fmt(FL[IS])}  OOS {fmt(FL[OOS])}  by yr " + ' '.join(f"{v:.1f}" for v in FL[P].groupby(FL[P].index.year).apply(sh)))
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 fill 0.50', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    base = .7 * ((1 - S5 * Ns) * sr + S5 * Rs) + .3 * SH + .1 * BTC - .1 * mr
    print(f"  {nm[5:]}: corr flagship {base[P].corr(FL[P]):.2f}, 2024 corr {base['2024'].corr(FL['2024']):.2f}")
    for f in (0.1, 0.2, 0.3):
        r = base + f * FL - f * mr; x = r[P]
        print(f"    flag {f}: all {fmt(x)}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}  w/o best 10 {sh(x.drop(x.nlargest(10).index)):.2f}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))

# Joint grid (IS pick): shells w, flagship f, BTC b on stack + sleeve (12%/3% by QQQ 200d).
print("\njoint grid shells/flagship/BTC, IS top 3")
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 fill 0.50', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0); core = (1 - S5 * Ns) * sr + S5 * Rs
    J = lambda w, f, b: (1 - w) * core + w * SH + (f + b) * -mr + f * FL + b * BTC
    for _, (w, f, b) in sorted(((sh(J(*p)[IS]), p) for p in itertools.product((.2, .3, .4, .5), (0, .1, .2, .3), (0, .1, .2))), reverse=True)[:3]:
        r = J(w, f, b); x = r[P]
        print(f"  {nm[5:].replace(' a1.0 m1 vix>13', ''):12s} shells {w} flag {f} BTC {b}: all {fmt(x)}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}  w/o best 10 {sh(x.drop(x.nlargest(10).index)):.2f}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))

# Unfitted allocations (stop hook: OOS must reach 3, IS-picked weights don't count).
# (a) inverse-vol: weight_i ∝ 1/vol_i (63d, lagged one day) over core, shells, flagship, BTC, MR; gross g, margin on gross above 1.
# (b) walk-forward: the joint grid refit each January on all prior days from 2020-03, applied to that year only.
print("\nunfitted allocations")
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 fill 0.50', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0); core = (1 - S5 * Ns) * sr + S5 * Rs
    Z = pd.DataFrame({'core': core, 'SH': SH, 'FL': FL, 'BTC': BTC, 'MR': MR})
    iv = 1 / Z.rolling(63).std().shift(); W = iv.div(iv.sum(1), axis=0)
    for g in (1.0, 1.3, 1.6):
        r = g * (W * Z).sum(1) - (g - 1) * mr; x = r[P]
        print(f"  {nm[5:].replace(' a1.0 m1 vix>13', ''):12s} inv-vol gross {g}: all {fmt(x)}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))
    J = lambda w, f, b: (1 - w) * core + w * SH + (f + b) * -mr + f * FL + b * BTC
    grid = list(itertools.product((.2, .3, .4, .5), (0, .1, .2, .3), (0, .1, .2))); wf = pd.Series(0., sess); picks = []
    for y in range(2021, 2027):
        tr = P & (sess < f'{y}-01-01'); p = max(grid, key=lambda p: sh(J(*p)[tr])); picks.append(p)
        te = sess.year == y; wf[te] = J(*p)[te]
    x = wf[sess >= '2021-01-01']
    print(f"  {nm[5:].replace(' a1.0 m1 vix>13', ''):12s} walk-forward 2021+: {fmt(x)}  OOS {fmt(wf[OOS])}  picks {picks}")
