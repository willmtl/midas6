"""(1) pe_z_levels.py without the Covid crash entries (Feb-May 2020), and by year. (2) P/E z <= level at month-end, then buy the first
RSI(14) crossover within 63 sessions, at the next close. Crossovers: RSI over its own 14-day EMA (the repo's "reversal"), over 30, over
50. Control: the same crossover on stocks with z > -0.5. Excess over equal-weight members; t = month-clustered (sandwich).
  python -I engine/experiments/pe_z_rsi.py engine/.cache/pe_z"""
import json, os, sys
import numpy as np
import pandas as pd

P = sys.argv[1]; pk = pd.read_pickle(f'{P}/z_panel.pkl'); Z, ZN, M = pk['Z'], pk['ZN'], pk['M']
D = {}
for t in Z.columns:
    f = f'{P}/d1/{t}.json'
    if os.path.exists(f): j = json.load(open(f)); s = pd.Series(j['a'], pd.to_datetime(j['t'], unit='s').normalize(), dtype=float).dropna(); D[t] = s[~s.index.duplicated(keep='last')]
X = pd.DataFrame(D).sort_index(); X = X[X.notna().sum(axis=1) > 200]; ix = X.index; n = len(X); Z, ZN, M = (q.reindex(columns=X.columns) for q in (Z, ZN, M))
r = X.pct_change(fill_method=None); r = r.where(r.abs() < .8); ok = (M & Z.notna()).astype(float).reindex(ix, method='ffill').shift(1).fillna(0) > 0
U = (1 + r.where(ok).mean(axis=1).fillna(0)).cumprod().values; V = X.ffill(limit=3).values
up = r.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-r.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean(); rsi = 100 * up / (up + dn); e14 = rsi.ewm(span=14, adjust=False).mean()
crs = lambda a: (a & ~a.shift(1, fill_value=False)).values
K = {'RSI over its 14d EMA': crs(rsi > e14), 'RSI over its EMA, from < 40': crs(rsi > e14) & (rsi.shift(1) < 40).values, 'RSI over 30': crs(rsi > 30), 'RSI over 50': crs(rsi > 50)}
H = (21, 63, 126, 252); both = pd.DataFrame(np.where(Z.notna() & ZN.notna(), np.maximum(Z, ZN), np.nan), Z.index, Z.columns)


def entries(z, lv):
    o = []; v = z.values; m = M.values; pos = [ix.searchsorted(d, side='right') - 1 for d in z.index]
    for c in range(v.shape[1]):
        armed = True
        for i in range(len(v)):
            x = v[i, c]
            if np.isnan(x): continue
            if x > -1: armed = True
            if armed and x <= lv and m[i, c] and z.index[i] >= pd.Timestamp('2013-01-31') and np.isfinite(V[pos[i], c]): o.append((pos[i], c)); armed = False
    return o


def ctl():   # not-cheap member, one event per stock per year
    w = ((Z > -.5) & M); o = []
    for c in range(w.shape[1]):
        last = -999
        for i in np.flatnonzero(w.values[:, c]):
            if Z.index[i] >= pd.Timestamp('2013-01-31') and i - last >= 12: o.append((ix.searchsorted(Z.index[i], side='right') - 1, c)); last = i
    return o


covid = lambda i: pd.Timestamp('2020-02-15') <= ix[i] <= pd.Timestamp('2020-05-31')


def st(ev, h):
    ev = [(i, c) for i, c in ev if i + 1 + h < n]
    if len(ev) < 15: return f'{h}d n{len(ev)}'
    i, c = np.array(ev).T; x = V[i + 1 + h, c] / V[i + 1, c] - U[i + 1 + h] / U[i + 1]; g = np.isfinite(x); x = x[g]; d = ix[i[g]]; e = pd.Series(x - x.mean()).groupby(np.asarray(d.to_period('M').astype(str))).sum(); t = x.mean() * len(x) / (e @ e) ** .5; a = d < '2020'
    return f'{h}d {x.mean() * 100:+5.1f}% med {np.median(x) * 100:+5.1f} beat {(x > 0).mean() * 100:3.0f}% t{t:+4.1f} [{x[a].mean() * 100:+5.1f}|{x[~a].mean() * 100:+5.1f}]'


print('=== 1. buy at once, excess, with and without entries of Feb 15 - May 31 2020')
for nm, z in (('P/E z', Z), ('both', both)):
    for lv in (-1.5, -2, -2.5, -3):
        e = entries(z, lv); x = [q for q in e if not covid(q[0])]
        print(f'{nm} <= {lv} all n{len(e)}: ', '  '.join(st(e, h) for h in (21, 252))); print(f'{"":14s}no Covid n{len(x)}: ', '  '.join(st(x, h) for h in H))
e = [q for q in entries(Z, -2.5) if q[0] + 253 < n]; y = pd.Series([V[i + 253, c] / V[i + 1, c] - U[i + 253] / U[i + 1] for i, c in e], ix[[i for i, _ in e]]); print('z <= -2.5, 12m excess by entry year: ', {int(k): f'{v.mean() * 100:+.0f}% n{len(v)}' for k, v in y.groupby(y.index.year)})


def fire(ev, T_, w=63):
    o, lag, chg = [], [], []
    for i, c in ev:
        k = np.flatnonzero(T_[i + 1:min(i + 1 + w, n - 1), c])
        if len(k): j = i + 1 + k[0]; o.append((j, c)); lag.append(k[0] + 1); chg.append(V[j + 1, c] / V[i + 1, c] - 1)
    return o, lag, chg


print('\n=== 2. z level, then first RSI crossover within 63 sessions; entries near Covid removed in the "no Covid" rows')
C = ctl()
for lv in (-2, -2.5, -3):
    E = entries(Z, lv); print(f'--- z <= {lv}'); X_ = [q for q in E if not covid(q[0])]; print(f'{"buy at once, no Covid":40s} n{len(X_):4d} ', '  '.join(st(X_, h) for h in H))
    for k, T_ in K.items():
        o, lag, chg = fire(E, T_); x = [q for q in o if not covid(q[0])]; print(f'{k:32s} all     n{len(o):4d} ', '  '.join(st(o, h) for h in H)); print(f'{"":32s} no Covid n{len(x):4d} ', '  '.join(st(x, h) for h in H), f'| waits {np.median(lag):.0f} sessions, price vs buying at once {np.median(chg) * 100:+.1f}%')
print('--- control: not cheap (z > -0.5), no Covid')
for k, T_ in K.items(): x = [q for q in fire(C, T_)[0] if not covid(q[0])]; print(f'{k:41s} n{len(x):4d} ', '  '.join(st(x, h) for h in H))
print('\n=== 3. paired, z <= -2 no Covid: same stocks, RSI entry minus buying at once, both to 252 sessions after the z signal')
E = [q for q in entries(Z, -2) if not covid(q[0]) and q[0] + 253 < n]
for k, T_ in K.items():
    a, b = [], []
    for i, c in E:
        w = np.flatnonzero(T_[i + 1:i + 64, c]); f = V[i + 253, c] / V[i + 1, c] - 1; j = i + 2 + w[0] if len(w) else None; a.append(f); b.append(V[i + 253, c] / V[j, c] - 1 if j else 0.)
    a, b = np.array(a), np.array(b); g = np.isfinite(a) & np.isfinite(b); print(f'{k:30s} at once {a[g].mean() * 100:+.1f}%, RSI {b[g].mean() * 100:+.1f}%, RSI better in {(b[g] > a[g]).mean() * 100:.0f}% (n{g.sum()})')
print('\n=== 4. now'); L = Z.index[-1]
for t in Z.columns[(Z.loc[L] <= -2) & M.loc[L]]:
    c = X.columns.get_loc(t); w = np.flatnonzero(K['RSI over its 14d EMA'][-15:, c]); print(f'{t} z {Z.loc[L, t]:.1f} RSI {rsi[t].iloc[-1]:.0f} vs EMA {e14[t].iloc[-1]:.0f}', f'crossed up {14 - w[-1]} sessions ago' if len(w) else 'no cross in 15 sessions', 'ON' if rsi[t].iloc[-1] > e14[t].iloc[-1] else 'off', end=' | ')

print('\n\n=== 5. stress on z <= -2.5 + RSI back over 30 (no Covid entries)')
NC = lambda o: [q for q in o if not covid(q[0])]
for lv in (-2, -2.25, -2.5, -2.75, -3):
    E = entries(Z, lv); print(f'z <= {lv}: ', ' || '.join(f'RSI over {k} n{len(o)} {st(o, 21)}' for k in (25, 30, 35, 40) for o in [NC(fire(E, crs(rsi > k))[0])]))
E = entries(Z, -2.5)
for w in (21, 42, 63, 126): o = NC(fire(E, K['RSI over 30'], w)[0]); print(f'cross within {w} sessions n{len(o)}', st(o, 21), st(o, 63))
o = NC(fire(entries(both, -2.5), K['RSI over 30'])[0]); print('both P/E measures', len(o), st(o, 21), st(o, 63))
o = NC(fire(E, K['RSI over 30'])[0]); T21 = pd.Series([V[i + 22, c] / V[i + 1, c] - U[i + 22] / U[i + 1] for i, c in o if i + 22 < n], [ix[i] for i, c in o if i + 22 < n]); s = T21.sort_values(); k = max(1, len(s) // 20)
print(f'21d mean {T21.mean() * 100:+.1f}%, without best 5% {s.iloc[:-k].mean() * 100:+.1f}%, worst {s.iloc[0] * 100:+.0f}%, months with an entry {T21.index.to_period("M").nunique()}; by year', {int(a): f'{b.mean() * 100:+.1f}% n{len(b)}' for a, b in T21.groupby(T21.index.year)})
rng = np.random.default_rng(1); cells = [(lv, k) for lv in (-2, -2.5, -3) for k in K]; ev = {q: [(i, c) for i, c in NC(fire(entries(Z, q[0]), K[q[1]])[0]) if i + 22 < n] for q in cells}
F = V[22:] / V[1:-21] - (U[22:] / U[1:-21])[:, None]; act = {i: np.flatnonzero(ok.values[i] & np.isfinite(F[i])) for i in {i for v in ev.values() for i, _ in v}}
def tst(x, m): x = np.asarray(x); g = np.isfinite(x); x = x[g]; m = np.asarray(m)[g]; e = np.zeros(m.max() + 1); np.add.at(e, m, x - x.mean()); return x.mean() * len(x) / (e @ e) ** .5
mon = ix.year.values * 12 + ix.month.values - 2012 * 12; mx = [max(tst([F[i, a[int(u * len(a))]] for (i, _), u in zip(v, rng.random(len(v))) for a in [act[i]]], [mon[i] for i, _ in v]) for v in ev.values()) for _ in range(500)]
real = max(tst([F[i, c] for i, c in v], [mon[i] for i, _ in v]) for v in ev.values()); print(f'best of the 12 level x crossover cells at 21d: t {real:.1f}; random stocks on the same dates reach it p = {np.mean(np.array(mx) >= real):.3f}')
L = Z.index[-1]; print('now z <= -2.5:', {t: (round(float(Z.loc[L, t]), 1), f'RSI {rsi[t].iloc[-1]:.0f}', 'crossed 30 ' + (f'{62 - np.flatnonzero(K["RSI over 30"][-63:, X.columns.get_loc(t)])[-1]} sessions ago' if K['RSI over 30'][-63:, X.columns.get_loc(t)].any() else 'not in 63')) for t in Z.columns[(Z.loc[L] <= -2.5) & M.loc[L]]})
