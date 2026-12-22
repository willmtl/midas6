"""Second filters on two wheel leads. (b) held-shares bull put 0.10/0.02 (wheel_held_spread_tiltfix): replace the
'QQQ < -1% day -> x3 else x2' size rule with QQQ 20d drawdown >= 3% / 5%, RSI14 < 40, Sortino14 < 0 (all at the entry
close). path() is linear in k, so one k=1 run per mask gives every rule and the random-day placebo. (a) late-week take +
re-sell on an up-0.5% day with QQQ > 200d SMA (wheel_intraday_late): add RSI14 < 70 / > 50, Sortino14 > 0, 20d DD < 3%,
QQQ > 50d SMA (prior close), first trigger per put, and book it on the final wheel as an overlay (1x equity notional)."""
import os
import numpy as np
import pandas as pd
from engine.indicators import rsi
from engine.experiments.wheel_gated_put_check import path, LOG, S, sess, fs, edge, IS, OOS, E0
from engine.experiments.wheel_overlay_grid import SIT

p = S.reindex(sess)
r1 = p.pct_change()
dd20 = p / p.rolling(20).max() - 1
rsi14 = rsi(p, 14)
srt14 = r1.rolling(14).mean() / r1.clip(upper=0).pow(2).rolling(14).mean().pow(0.5)
w0 = E0.pct_change().fillna(0)
eq = lambda ret: E0.iloc[0] * (1 + ret).cumprod()
row = lambda name, g: f"{name:22s} {fs(g)} edge {edge(g, 'all'):+.2f} H1 {edge(g[IS], 'is'):+.2f} H2 {edge(g[OOS], 'oos'):+.2f}"
out = []
say = lambda s: (print(s, flush=True), out.append(s))

# ---- (b) held-shares bull put, x3 rules -------------------------------------------------------------------------
H = SIT['held no call'] | SIT['call open']
legs = (('P', 0.10, -1), ('P', 0.02, 1))


def unit(mask):
    """Overlay return per trade at k=1: (entry days, Series of entry day per session or NaT, overlay ret per session)."""
    g = path(mask, k=1, legs=legs, fee=0.65, slip=0.25)[0]
    ret = g.pct_change(); ret.iloc[0] = g.iloc[0] / E0.iloc[0] - 1
    own = pd.Series(pd.NaT, sess)
    for d, x, *_ in LOG:
        own[(sess >= d) & (sess <= x)] = d
    return pd.DatetimeIndex([l[0] for l in LOG]), own, ret - w0


def apply(u, k):
    """k: Series of size by entry day."""
    _, own, ov = u
    return eq(w0 + ov * k.reindex(own).fillna(0).values)


RULES = {'fixed 2': lambda d: False, 'QQQ day < -1% (now)': lambda d: r1[d] < -0.01,
         'DD20 >= 3%': lambda d: dd20[d] <= -0.03, 'DD20 >= 5%': lambda d: dd20[d] <= -0.05,
         'RSI14 < 40': lambda d: rsi14[d] < 40, 'Sortino14 < 0': lambda d: srt14[d] < 0}
kk = lambda ent, f: pd.Series([3.0 if f(d) else 2.0 for d in ent], ent)

say('(b) held bull put 0.10/0.02, x3 when gate else x2: CAGR/Sharpe/MaxDD, edge vs final wheel frontier, H1 <= 2023, H2 2024+')
U = unit(H)
ent = U[0]
base = {}
rng = np.random.default_rng(0)
for name, f in RULES.items():
    g = apply(U, kk(ent, f)); base[name] = edge(g, 'all')
    on = np.array([bool(f(d)) for d in ent])
    pl = np.array([edge(apply(U, pd.Series(np.where(rng.random(len(ent)) < on.mean(), 3.0, 2.0), ent)), 'all') for _ in range(500)])
    say(row(name, g) + f" | x3 on {on.mean():.0%} of {len(ent)} trades | placebo 500 mean {pl.mean():+.2f} p {(pl >= base[name]).mean():.3f}")
res = {}
for seed in range(12):
    u = unit(H & (np.random.default_rng(seed).random(len(H)) > 0.10))
    for name, f in RULES.items():
        g = apply(u, kk(u[0], f)); res[seed, name] = (edge(g, 'all'), edge(g[IS], 'is'), edge(g[OOS], 'oos'))
say('12 subsamples (10% of held days dropped): wins vs fixed 2 / vs day<-1% (all, H1, H2) | mean edge all')
for name in RULES:
    e = np.array([res[s, name] for s in range(12)])
    w2 = (e > np.array([res[s, 'fixed 2'] for s in range(12)])).sum(0)
    w1 = (e > np.array([res[s, 'QQQ day < -1% (now)'] for s in range(12)])).sum(0)
    say(f"  {name:22s} vs fixed 2 {w2[0]:2d}/{w2[1]:2d}/{w2[2]:2d} | vs day<-1% {w1[0]:2d}/{w1[1]:2d}/{w1[2]:2d} | mean {e[:, 0].mean():+.2f} worst {e[:, 0].min():+.2f}")

# ---- (a) late-week take + re-sell, second filters ---------------------------------------------------------------
src = open('engine/experiments/wheel_intraday_late.py').read().split('# bull filters')[0]
ns = {}
exec(src, ns)
r = ns['r']
r = r[r.kind == 'up 0.50%'].copy()
pr = lambda s: s.shift(1).reindex(r.d).fillna(False).values   # known at the prior close
F = {'200d only': pr(p > p.rolling(200).mean())}
F |= {'+ RSI14 < 70': F['200d only'] & pr(rsi14 < 70), '+ RSI14 > 50': F['200d only'] & pr(rsi14 > 50),
      '+ Sortino14 > 0': F['200d only'] & pr(srt14 > 0), '+ DD20 < 3%': F['200d only'] & pr(dd20 > -0.03),
      '+ QQQ > 50d SMA': F['200d only'] & pr(p > p.rolling(50).mean())}
T = lambda v: v.mean() / v.std() * np.sqrt(len(v)) if len(v) > 2 else np.nan


def book(z):
    """Wheel + take/re-sell P&L ($/share x 1x-equity shares), booked 5 sessions after the old put's expiry.
    shortcut: booking day approximates the new put's expiry (not stored in rows); fine for annual stats, not daily paths."""
    ov = pd.Series(0.0, sess)
    for _, x in z.iterrows():
        i = min(sess.searchsorted(pd.Timestamp(x.d)), len(sess) - 1)
        bd = sess[min(sess.searchsorted(ns['pd'].Timestamp(r.loc[x.name, 'd'])) + 5, len(sess) - 1)]
        ov[bd] += x.tot * E0.iloc[i] / p.iloc[i] / E0[bd]
    return eq(w0 + ov)


say('\n(a) late-week up-0.5% take + re-sell, first trigger per put; per-put $/share and the wheel overlay at 1x equity')
first = lambda m: r[m].sort_values('d').groupby('f').head(1)
ref = first(F['200d only'])
for name, m in F.items():
    z = first(m); g = book(z)
    is_, oos = z[z.d <= '2023-12-31'], z[z.d > '2023-12-31']
    pl = np.array([edge(book(ref.sample(len(z), random_state=s)), 'all') for s in range(300)]) if name != '200d only' else np.array([np.nan])
    say(f"{name:16s} puts {len(z):3d} ${z.tot.mean():+.3f} t {T(z.tot):+.2f} (H1 n {len(is_)} t {T(is_.tot):+.2f}, H2 n {len(oos)} t {T(oos.tot):+.2f}) | "
        + row('', g).strip() + (f" | placebo 300 (random 200d puts) p {(pl >= edge(g, 'all')).mean():.3f}" if name != '200d only' else ''))
say('12 subsamples (10% of rows dropped): wins vs 200d only (all/H1/H2), mean edge')
sub = {}
for seed in range(12):
    keep = np.random.default_rng(seed).random(len(r)) > 0.10
    for name, m in F.items():
        g = book(first(m & keep)); sub[seed, name] = (edge(g, 'all'), edge(g[IS], 'is'), edge(g[OOS], 'oos'))
for name in F:
    e = np.array([sub[s, name] for s in range(12)]); w = (e > np.array([sub[s, '200d only'] for s in range(12)])).sum(0)
    say(f"  {name:16s} wins {w[0]:2d}/{w[1]:2d}/{w[2]:2d} mean {e[:, 0].mean():+.2f}")
_tmp = str('engine/reports/wheel_gate_late_held.txt') + ".tmp"
open(_tmp, 'w').write('\n'.join(out) + '\n')
os.replace(_tmp, 'engine/reports/wheel_gate_late_held.txt')
