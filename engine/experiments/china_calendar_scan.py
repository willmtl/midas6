"""Follow-up to sse_lunar_new_year: any other yearly moment like it? CSI 500 / 1000 (small), CSI 300 (large), 2005+, then ASHS / ASHR.
Events: every exchange holiday, turn of each month, Two Sessions (NPC opens Mar 5; May 22 in 2020), calendar months, and a blind
scan of 8-session windows over the year picked on 2005-14 and scored on 2015+. Price only for indexes; ETFs net 10 bp.
  python -I engine/experiments/china_calendar_scan.py engine/.cache/sse"""
import json, sys
import numpy as np
import pandas as pd

P = sys.argv[1]; rng = np.random.default_rng(3)


def em(k):
    v = [z.split(',') for z in json.load(open(f'{P}/em_{k}.json', encoding='utf-8'))['data']['klines']]
    return pd.Series([float(z[2]) for z in v], pd.to_datetime([z[0] for z in v]))


def yh(s):
    r = json.load(open(f'{P}/{s}.json'))['chart']['result'][0]
    ix = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).normalize()
    x = pd.Series(r['indicators']['adjclose'][0]['adjclose'], ix).dropna(); return x[~x.index.duplicated(keep='last')]


C = pd.DataFrame({k: em(k) for k in ('csi500', 'csi1000', 'csi300')}).dropna(); T = C.index; n = len(T); V = np.log(C.values)
yr = T.year.values; ETF = {k: yh(k) for k in ('ASHS', 'ASHR')}
biz = np.array([np.busday_count(a.date(), b.date()) - 1 for a, b in zip(T[:-1], T[1:])] + [0])   # weekdays missed after each session
H = {}
for i in np.where(biz >= 1)[0]:
    f = T[i + 1]; g = (f - T[i]).days; mo, d = f.month, f.day
    k = 'Lunar New Year' if g >= 6 and T[i].month in (1, 2) else 'New Year' if (mo == 1 and d <= 8) else 'Qingming (Apr)' if mo == 4 and d <= 10 else \
        'Labour Day (May)' if (mo == 5 and d <= 15) or (mo == 4 and d > 24) else 'Dragon Boat (Jun)' if mo in (5, 6) else 'National Day (Oct)' if mo == 10 and T[i].month in (9, 10) and d <= 12 and g >= 5 else \
        'Mid-Autumn (Sep)' if mo in (9, 10) else None
    if k is None: print('unclassified', T[i].date(), f.date()); continue
    H.setdefault(k, {}).setdefault(f.year, i)
npc = {y: T.searchsorted(pd.Timestamp(y, 5, 22) if y == 2020 else pd.Timestamp(y, 3, 5)) - 1 for y in range(2005, 2027)}
H['Two Sessions open (Mar 5)'] = npc
ME = pd.Series(np.arange(n), T).groupby(T.to_period('M')).last()
for m in range(1, 13): H[f'turn of month, end of {pd.Timestamp(2000, m, 1):%b}'] = {p.year: i for p, i in ME.items() if p.month == m and i < n - 10 and p < T[-1].to_period('M')}


def d1(y):
    y = np.asarray(y, float)
    return f'{y.mean() * 100:+5.2f}% {(y > 0).sum():2d}/{len(y):2d} t{y.mean() / y.std(ddof=1) * len(y) ** .5:+4.1f}' if len(y) > 2 else f'n={len(y)}'


def ev(idx, a, z, col):
    return {y: np.exp(V[i + z, col] - V[i + a, col]) - 1 for y, i in idx.items() if i + a >= 0 and i + z < n}


def pr(idx, a, z, col, w):   # random window in the same years
    y = [q for q in ev(idx, a, z, col) if (q < 2015) == (w == 0)]
    if len(y) < 4: return np.nan
    f = np.full(n, np.nan); f[:n - (z - a)] = np.exp(V[z - a:, col] - V[:n - (z - a), col]) - 1
    dr = np.stack([rng.choice(f[(yr == q) & ~np.isnan(f)], 10000) for q in y]).mean(0); r = np.mean([ev(idx, a, z, col)[q] for q in y]); return (dr >= r).mean()


print('=== events: CSI 500, CSI 300 and difference  [2005-14 | 2015+]; p = random window same length and years, CSI 500')
WN = (('L-3 -> F+4', -3, 5), ('L-3 -> L', -3, 0), ('L -> F+4', 0, 5))
allp = []
for k, idx in H.items():
    print(f'{k} (n {len(idx)})')
    for lab, a, z in WN:
        s, l = ev(idx, a, z, 0), ev(idx, a, z, 2); o = []
        for w in (0, 1):
            y = [q for q in s if (q < 2015) == (w == 0)]; o.append((d1([s[q] for q in y]), d1([l[q] for q in y]), d1([s[q] - l[q] for q in y])))
        p = pr(idx, a, z, 0, 0), pr(idx, a, z, 0, 1); allp.append((k, lab, *p))
        print(f'   {lab:11s} small {o[0][0]} | {o[1][0]}   large {o[0][1]} | {o[1][1]}   small-large {o[0][2]} | {o[1][2]}   p {p[0]:.3f} / {p[1]:.3f}')
q = pd.DataFrame(allp, columns=['ev', 'win', 'p1', 'p2']); print(f'\n{len(q)} tests; good in both halves (p < .10 each):'); print(q[(q.p1 < .1) & (q.p2 < .1)].round(3).to_string(index=False)); print('bad in both halves (p > .90 each):'); print(q[(q.p1 > .9) & (q.p2 > .9)].round(3).to_string(index=False))

print('\n=== calendar months: CSI 500 | CSI 1000 | CSI 300 | small-large  [2005-14 | 2015+]')
M = C.resample('ME').last().pct_change().dropna(); M = M[M.index <= T[-1] + pd.Timedelta(days=0)]
for m in range(1, 13):
    x = M[M.index.month == m]; a, b = x[x.index.year < 2015], x[x.index.year >= 2015]; print(f'{m:2d}', ' || '.join(f'{d1(u)} | {d1(v)}' for u, v in ((a.csi500, b.csi500), (a.csi1000, b.csi1000), (a.csi300, b.csi300), (a.csi500 - a.csi300, b.csi500 - b.csi300))))

print('\n=== blind scan: 8-session window starting at the k-th session of the year, chosen on 2005-14, scored on 2015+')
first = {y: np.where(yr == y)[0][0] for y in range(2005, 2027)}
for nm, f in (('CSI 500', lambda i: np.exp(V[i + 8, 0] - V[i, 0]) - 1), ('small-large', lambda i: np.exp(V[i + 8, 0] - V[i, 0]) - np.exp(V[i + 8, 2] - V[i, 2]))):
    A = np.array([[f(first[y] + k) if first[y] + k + 8 < n else np.nan for k in range(0, 232)] for y in range(2005, 2027)]); t = lambda B: np.nanmean(B, 0) / np.nanstd(B, 0, ddof=1) * (~np.isnan(B)).sum(0) ** .5
    t1, t2 = t(A[:10]), t(A[10:]); print(nm, f'rank corr of window quality between halves {pd.Series(t1).corr(pd.Series(t2), method="spearman"):+.2f}')
    used = []
    for k in np.argsort(-t1):
        if all(abs(k - u) >= 8 for u in used): used.append(k)
        if len(used) == 6: break
    for k in used: print(f'   start session {k:3d} (~{T[first[2023] + k]:%b %d}) 2005-14 {d1(A[:10, k])} | 2015+ {d1(A[10:, k][~np.isnan(A[10:, k])])}')

print('\n=== ETFs 2015+, net 10 bp, L-3 -> F+4 and L -> F+4')
for k, idx in H.items():
    o = []
    for e, x in ETF.items():
        at = lambda d: x.index.searchsorted(d, side='right') - 1
        for a in (-3, 0): o.append(f"{e} {'L-3' if a else 'L'} " + d1([x.iloc[at(T[i + 5])] / x.iloc[at(T[i + a])] - 1.001 for y, i in idx.items() if y >= 2015 and i + 5 < n]))
    print(f'{k:32s}', ' | '.join(o))

print('\n=== end of October, L -> F+4: ASHR vs SPY, by year; index 2005+')
i_ = H['turn of month, end of Oct']; A, S_ = ETF['ASHR'], yh('SPY'); g = lambda x, i, a, z: x.iloc[x.index.searchsorted(T[i + z], side='right') - 1] / x.iloc[x.index.searchsorted(T[i + a], side='right') - 1] - 1
y = {k: g(A, i, 0, 5) for k, i in i_.items() if k >= 2015}; s = {k: g(S_, i, 0, 5) for k, i in i_.items() if k >= 2015}
print('ASHR %', {k: round(float(v) * 100, 1) for k, v in y.items()}); print('SPY  %', {k: round(float(v) * 100, 1) for k, v in s.items()}); print('minus SPY', d1([y[k] - s[k] for k in y]), '| ASHR less best 2', round(float(np.mean(sorted(y.values())[:-2])) * 100, 2))
print('CSI 300 %', {k: round(float(v) * 100, 1) for k, v in ev(i_, 0, 5, 2).items()})
col = [np.array([v for k, v in ev(H[f'turn of month, end of {pd.Timestamp(2000, m, 1):%b}'], 0, 5, 2).items() if k >= 2015]) for m in range(1, 13)]
tt = [c_.mean() / c_.std(ddof=1) * len(c_) ** .5 for c_ in col]; f = np.exp(V[5:, 2] - V[:-5, 2]) - 1; yy = yr[:-5]; mx = []
pool = {q: f[yy == q] for q in range(2015, 2027)}
for _ in range(5000):
    B = np.stack([rng.choice(pool[q], 12) for q in pool]); mx.append((B.mean(0) / B.std(0, ddof=1) * 12 ** .5).max())
print(f'best of 12 month-ends, CSI 300 2015+: t {max(tt):.1f}, p {(np.array(mx) >= max(tt)).mean():.3f}')

print('\n=== ASHR turn-of-month rule (US calendar, last session + first 3, net 10 bp) by month-end, 2015+')
r = A.pct_change().dropna(); r = r[r.index < r.index[-1].to_period('M').to_timestamp()]; e = pd.Series(np.arange(len(r)), r.index).groupby(r.index.to_period('M')).last()
t = pd.Series({p: np.prod(1 + r.values[i:i + 4]) - 1.001 for p, i in e.items() if p.year >= 2015 and i + 3 < len(r)})
for m in range(1, 13): print(f'{pd.Timestamp(2000, m, 1):%b} {d1(t[t.index.month == m])}', end='   ')
print('\nall', d1(t), '| without Oct', d1(t[t.index.month != 10]), '| without Oct and Jan-Feb', d1(t[~t.index.month.isin([1, 2, 10])]))
