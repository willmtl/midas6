# Allocation by market regime between the stack, the 4%-day sleeve and the shell short book (user goal 2026-12-22: "find the
# perfect allocation between all our techniques depending on market condition, reach 3 sharpe"). stack_regime.py showed the stack
# earns mostly when VIX >= 20 or QQQ < 200d. Grid per regime: stack size k (above 1 borrowed at T-bill + 1.5%, below 1 idle cash at
# T-bill) and shell weight w; the sleeve stays 5 x 6% funded from the stack. Pick on IS 2020-23 only, report OOS 2024+.
# shortcut: daily rebalance on the prior day's regime; live, resize the next put / calendar instead (weekly).
import itertools
import engine.data as D_
_b = D_.bars; D_.bars = lambda tk, start="2019-01-01", end=None: _b(tk, start, end or "2026-12-20")   # shortcut: EODHD 402 (quota), bars pinned to the 2026-12-20 cache
from engine.experiments import auditor_scan as A
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
G = pd.read_csv('engine/.cache/stack_cal_fill.csv', index_col=0, parse_dates=True)
df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
SH = A.book(clean, 2015, fee=0.20)[0].pct_change().reindex(sess).fillna(0)
R, N = sleeve(T[T.entry == 'pullback10'], 5)
tb = (D_.fred('DTB3') / 100).reindex(sess).ffill().fillna(0) / 252; mr = tb + 0.015 / 252
VX = D_.fred('VIXCLS').reindex(sess, method='ffill').shift(1)
REG = {'VIX>=20': (VX >= 20).values, 'QQQ<200d': (q / q.rolling(200).mean() < 1).reindex(sess, method='ffill').shift(1).fillna(False).values.astype(bool)}
IS, OOS = (sess >= '2020-03-01') & (sess < '2024-01-01'), sess >= '2024-01-01'
sh = lambda r: r.mean() / r.std() * 252 ** .5
cg = lambda r: ((1 + r).prod() ** (252 / len(r)) - 1) * 100
dd = lambda r: ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100
fmt = lambda r: f"{cg(r):5.1f}/{sh(r):4.2f}/{dd(r):5.1f}"
def mix(core, hi, k0, k1, w0, w1):
    k, w = np.where(hi, k1, k0), np.where(hi, w1, w0)
    return (1 - w) * (k * core - np.where(k > 1, (k - 1) * mr, (k - 1) * tb)) + w * SH
K, W = (0.5, 0.75, 1.0, 1.25, 1.5), (0.0, 0.2, 0.3, 0.4, 0.5)
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 fill 0.50', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0); core = (1 - .3 * N) * sr + .3 * R
    print(f"\n{nm[5:]}   static k1 w.3: all {fmt(mix(core, REG['VIX>=20'], 1, 1, .3, .3)[sess >= '2020-03-01'])}  IS {fmt(mix(core, REG['VIX>=20'], 1, 1, .3, .3)[IS])}  OOS {fmt(mix(core, REG['VIX>=20'], 1, 1, .3, .3)[OOS])}")
    for rn, hi in REG.items():
        res = sorted(((sh(mix(core, hi, *p)[IS]), p) for p in itertools.product(K, K, W, W)), reverse=True)
        for s_, p in res[:3]:
            r = mix(core, hi, *p)
            print(f"  {rn:8s} k calm/{rn} {p[0]}/{p[1]} w {p[2]}/{p[3]}: all {fmt(r[sess >= '2020-03-01'])}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}")

# Vol targeting instead of regime thresholds: stack+sleeve size k = target / trailing 20-day vol (prior day), capped 0.5-1.5;
# shell book sized the same way on its own vol (risk parity between the two). One parameter each, picked on IS.
print("\nvol target (ann %): stack-core target / shell weight scheme")
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 fill 0.50', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0); core = (1 - .3 * N) * sr + .3 * R
    vc = core.rolling(20).std().shift(1) * 252 ** .5; vs = SH.rolling(60).std().shift(1) * 252 ** .5
    for tv in (0.10, 0.12, 0.15, 0.18):
        k = (tv / vc).clip(0.5, 1.5).fillna(1).values
        for w in (0.2, 0.3):
            r = pd.Series((1 - w) * (k * core - np.where(k > 1, (k - 1) * mr, (k - 1) * tb)) + w * SH, sess)
            print(f"  {nm[5:].replace(' a1.0 m1 vix>13', ''):12s} tv {tv:.2f} w {w}: all {fmt(r[sess >= '2020-03-01'])}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}")

# Left-overs (stop-hook 2026-12-22): (a) sleeve slot size by regime, (b) VIX regime with a buffer (enter >= 22, leave < 18).
def hyst(v, on, off):
    s, out = False, []
    for x in v:
        s = (x >= on) if not s else not (x < off); out.append(s)
    return np.array(out)
REG2 = {'VIX>=20': REG['VIX>=20'], 'QQQ<200d': REG['QQQ<200d'], 'VIX 22/18 buffer': hyst(VX.fillna(0).values, 22, 18)}
print("\nsleeve slot size by regime (5 slots, from the stack) + shells 30%; and k/w rule on the buffered VIX regime")
for nm in ('A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 mid'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    for rn, hi in REG2.items():
        best = []
        for s0, s1 in itertools.product((0.03, 0.06, 0.09, 0.12), repeat=2):
            S5 = np.where(hi, s1, s0) * 5
            r = pd.Series(.7 * ((1 - S5 * N) * sr + S5 * R) + .3 * SH, sess); best.append((sh(r[IS]), (s0, s1), r))
        for _, p, r in sorted(best, key=lambda z: -z[0])[:2]:
            print(f"  {nm[5:9]} {rn:16s} slot calm/hi {p[0]}/{p[1]}: all {fmt(r[sess >= '2020-03-01'])}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}")
    core = (1 - .3 * N) * sr + .3 * R; hb = REG2['VIX 22/18 buffer']
    res = sorted(((sh(mix(core, hb, *p)[IS]), p) for p in itertools.product(K, K, W, W)), reverse=True)[:2]
    for _, p in res:
        r = mix(core, hb, *p); print(f"  {nm[5:9]} buffer k {p[0]}/{p[1]} w {p[2]}/{p[3]}: all {fmt(r[sess >= '2020-03-01'])}  IS {fmt(r[IS])}  OOS {fmt(r[OOS])}")
