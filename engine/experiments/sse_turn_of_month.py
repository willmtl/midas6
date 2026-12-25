"""Follow-up to sse_patterns: the turn-of-month effect in the SSE Composite, stress-tested, and on ASHR / FXI / MCHI.
Position k: -1 = last session of the month, +1 = first. Current incomplete month dropped. ETF: own-calendar window, bought at
the close before it, sold at its last close; 5 bp per side. Also: ASHR US session after a big Shanghai day.
  python -I engine/experiments/sse_turn_of_month.py engine/.cache/sse"""
import json, sys
import numpy as np
import pandas as pd

P = sys.argv[1]; rng = np.random.default_rng(1); IS, OOS = slice(None, '2014'), slice('2015', None)


def load(s):
    r = json.load(open(f'{P}/{s}.json'))['chart']['result'][0]; q = r['indicators']['quote'][0]
    ix = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).normalize()
    d = pd.DataFrame({'open': q['open'], 'close': q['close'], 'adj': r['indicators']['adjclose'][0]['adjclose']}, index=ix)
    return d[~d.index.duplicated(keep='last')].dropna(subset=['close'])


D = {k: load(k) for k in ('000001.SS', 'ASHR', 'FXI', 'MCHI', 'SPY')}
R = {}
for k, d in D.items():
    x = d.adj.pct_change().dropna(); x = x[x.index < x.index[-1].to_period('M').to_timestamp()]
    g = pd.Series(0, x.index).groupby(x.index.to_period('M')); f = g.cumcount() + 1; b = -(g.cumcount(ascending=False) + 1)
    R[k] = pd.DataFrame({'r': x, 'f': f, 'b': b})


def mask(d, a, z): return (d.b >= -a) | (d.f <= z)   # last a + first z sessions


def tt(d, m): x, y = d.r[m], d.r[~m]; return (x.mean() - y.mean()) / np.sqrt(x.var() / len(x) + y.var() / len(y))


S = R['000001.SS']
print('=== mean bp by session position, SSE [IS | OOS]')
for k in list(range(-6, 0)) + list(range(1, 9)):
    m = S.b == k if k < 0 else S.f == k; print(f'{k:+d}: {S.r[IS][m[IS]].mean() * 1e4:+6.1f} | {S.r[OOS][m[OOS]].mean() * 1e4:+6.1f}')
print('=== windows (last a + first z): in minus out bp/day, t  [IS | OOS]')
for a in range(0, 4):
    print('  '.join(f"-{a}+{z}: {(d := S[IS]).r[mask(d, a, z)].mean() * 1e4 - d.r[~mask(d, a, z)].mean() * 1e4:+5.1f} t{tt(d, mask(d, a, z)):+.1f} | {(o := S[OOS]).r[mask(o, a, z)].mean() * 1e4 - o.r[~mask(o, a, z)].mean() * 1e4:+5.1f} t{tt(o, mask(o, a, z)):+.1f}" for z in range(1, 6)))
print('=== by era, window -1+3: in / out bp per day, t')
for a, z in (('1997', '2002'), ('2003', '2008'), ('2009', '2014'), ('2015', '2018'), ('2019', '2022'), ('2023', '2026')):
    d = S[a:z]; m = mask(d, 1, 3); print(a, z, f'{d.r[m].mean() * 1e4:+.1f} / {d.r[~m].mean() * 1e4:+.1f} t {tt(d, m):+.1f}')
for lab, w in (('IS', IS), ('OOS', OOS)):   # p for the best of 23 windows: shuffle within months by a random rotation
    d = S[w]; ws = [(a, z) for a in range(4) for z in range(1, 6)]; real = max(tt(d, mask(d, *q)) for q in ws); mx = []
    M = np.array([mask(d, *q).values for q in ws]); r0 = d.r.values; grp = [np.array(v) for v in d.reset_index(drop=True).groupby(d.index.to_period('M').values).indices.values()]
    for _ in range(1000):
        y = r0.copy()
        for g in grp: y[g] = np.roll(r0[g], rng.integers(len(g)))
        s = pd.DataFrame({'r': y}); best = -9
        for m in M: a_, b_ = y[m], y[~m]; best = max(best, (a_.mean() - b_.mean()) / np.sqrt(a_.var() / len(a_) + b_.var() / len(b_)))
        mx.append(best)
    print(f'{lab} best of 20 windows t {real:.1f}, p = {np.mean(np.array(mx) >= real):.3f}')


def st(x): e = (1 + x).cumprod(); return f"{(e.iloc[-1] ** (252 / len(x)) - 1) * 100:+5.1f}% Sh {x.mean() / x.std() * 252 ** .5:5.2f} DD {(e / e.cummax().clip(lower=1) - 1).min() * 100:4.0f}%"


print('=== rule: own only in window -1+3, 5 bp a side, vs hold; trades = one per month')
for k, d in R.items():
    for lab, w in (('<=2014', IS), ('2015+', OOS)):
        q = d[w]; m = mask(q, 1, 3).astype(float); x = q.r * m - m.diff().abs().fillna(0) * 5e-4
        v = [np.prod(1 + g) - 1 for _, g in q.r[m > 0].groupby((m.diff().fillna(1) > 0).cumsum()[m > 0])]; v = np.array(v) - .001
        top = np.sort(v)[:-max(1, len(v) // 20)]
        print(f"{k:10s}{lab:7s} rule {st(x)} | rest of month {st(q.r * (1 - m))} | hold {st(q.r)} | trade mean {v.mean() * 100:+.2f}% med {np.median(v) * 100:+.2f}% up {(v > 0).mean() * 100:.0f}% ex-top5% {top.mean() * 100:+.2f}% n{len(v)} | t in-out {tt(q, mask(q, 1, 3)):+.1f}")
print('=== China minus SPY inside the window 2015+, bp/day')
for k in ('ASHR', 'FXI', 'MCHI'):
    j = (R[k].r - R['SPY'].r).dropna()[OOS]; d = R[k].loc[j.index].assign(r=j); m = mask(d, 1, 3); print(k, f'{j[m].mean() * 1e4:+.1f} in, {j[~m].mean() * 1e4:+.1f} out, t {tt(d, m):+.1f}')

print('=== ASHR open to close after a Shanghai day (z = SSE % move)  net of 10 bp round trip not taken')
s = D['000001.SS'].close.pct_change()
for k in ('ASHR', 'FXI'):
    d = D[k]; j = pd.DataFrame({'s': s, 'x': d.close / d.open - 1}).dropna()[OOS]
    for lab, m in (('SSE > +2%', j.s > .02), ('SSE < -2%', j.s < -.02), ('SSE > +1%', j.s > .01), ('SSE < -1%', j.s < -.01), ('all', j.s > -9)):
        for w in (slice('2015', '2016'), slice('2017', None)): y = j.x[w][m[w]]; print(f"{k} {lab} {w.start}+: {y.mean() * 1e4:+.0f} bp med {y.median() * 1e4:+.0f} n{len(y)}", end='  ')
        print()
