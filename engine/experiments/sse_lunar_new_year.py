"""Follow-up to sse_patterns: SSE Composite and US-listed China ETFs around Lunar New Year (LNY).
L = last Shanghai session before the holiday, F = first one after. Index windows are in Shanghai sessions, close to close.
ETF windows in US sessions: Shanghai's F session ends ~02:00-03:00 ET on date F, so the ETF close before date F is the last
one before the reopening. 5 bp a side. IS to 2014, OOS 2015+.
  python -I engine/experiments/sse_lunar_new_year.py engine/.cache/sse"""
import json, sys
import numpy as np
import pandas as pd

P = sys.argv[1]; rng = np.random.default_rng(2)


def load(s):
    r = json.load(open(f'{P}/{s}.json'))['chart']['result'][0]; q = r['indicators']['quote'][0]
    ix = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).normalize()
    d = pd.DataFrame({'open': q['open'], 'close': q['close'], 'adj': r['indicators']['adjclose'][0]['adjclose']}, index=ix)
    return d[~d.index.duplicated(keep='last')].dropna(subset=['close'])


S = load('000001.SS'); c = S.close; n = len(c); T = S.index
gap = pd.Series(T, T).diff().dt.days.shift(-1)
L = np.where((gap >= 6) & T.month.isin([1, 2]))[0]
print('holidays', len(L), 'years', sorted({T[i + 1].year for i in L}) == list(range(1998, 2027)))


def d1(y):
    y = pd.Series(y).dropna(); t = y.mean() / y.std() * len(y) ** .5
    return f'{y.mean() * 100:+5.2f}% med {y.median() * 100:+5.2f} up {(y > 0).sum():2d}/{len(y):2d} t {t:+4.1f}'


def show(lab, y):
    y = pd.Series(y).dropna(); w = y.sort_values()
    print(f'{lab:36s} IS {d1(y[y.index < 2015])} | OOS {d1(y[y.index >= 2015])} | all {d1(y)} | less best 2 {w.iloc[:-2].mean() * 100:+.2f}%')


W = [('L-10 -> L', -10, 0), ('L-5 -> L', -5, 0), ('L -> F (reopening day)', 0, 1), ('L -> F+4 (reported before)', 0, 5), ('F -> F+4 (bought after reopening)', 1, 5),
     ('F -> F+9', 1, 10), ('F -> F+19', 1, 20), ('L -> F+9', 0, 10), ('L-3 -> F+4', -3, 5)]
print('\n=== index, Shanghai sessions')
win = lambda a, z, idx=L: {T[i + 1].year: c.iloc[i + z] / c.iloc[i + a] - 1 for i in idx if i + a >= 0 and i + z < n}
for lab, a, z in W: show(lab, win(a, z))
print('reopening gap at the open ', end=''); show('', {T[i + 1].year: S.open.iloc[i + 1] / c.iloc[i] - 1 for i in L})
print('F open -> F+4 close       ', end=''); show('', {T[i + 1].year: c.iloc[i + 5] / S.open.iloc[i + 1] - 1 for i in L if i + 5 < n})
print('\nyear by year L -> F+4 %:', {k: round(v * 100, 1) for k, v in win(0, 5).items()})

print('\n=== placebo: one random start per year, same length, 20,000 draws')
yr = T.year.values
for lab, a, z in W:
    real = np.array(list(win(a, z).values())); f = (c.shift(-(z - a)) / c - 1).values
    for q, ys, sel in (('all', range(1998, 2027), slice(None)), ('OOS', range(2015, 2027), slice(-12, None))):
        dr = np.stack([rng.choice(f[(yr == y) & ~np.isnan(f)], 20000) for y in ys])
        fe = np.stack([rng.choice(f[(yr == y) & (T.month.isin([1, 2, 3])) & ~np.isnan(f)], 20000) for y in ys])
        rr = real[sel]; print(f"{lab if q == 'all' else '':36s} {q}: p mean {(dr.mean(0) >= rr.mean()).mean():.3f}, p share up {((dr > 0).mean(0) >= (rr > 0).mean()).mean():.3f}, vs Jan-Mar only p mean {(fe.mean(0) >= rr.mean()).mean():.3f}")

print('\n=== turn-of-month overlap, L -> F+4')
g = pd.Series(0, T).groupby(T.to_period('M')); tom = ((g.cumcount() < 3) | (g.cumcount(ascending=False) == 0)).values
r = c.pct_change().values; a_, b_ = {}, {}
for i in L:
    k = np.arange(i + 1, i + 6); k = k[k < n]; y = T[i + 1].year; a_[y] = tom[k].sum(); b_[y] = np.prod(1 + r[k][~tom[k]]) - 1
print('turn-of-month days inside the 5, average:', round(np.mean(list(a_.values())), 2)); show('only the other days', b_)
v = win(0, 5); show('years with 0 overlap', {k: v[k] for k in v if a_[k] == 0}); show('years with overlap', {k: v[k] for k in v if a_[k] > 0})
m = c.resample('ME').last().pct_change(); print('February without L -> F+4 is not separable by month; February mean', round(m[m.index.month == 2].mean() * 100, 2))

print('\n=== US ETFs, net 10 bp round trip; and minus SPY')
SP = load('SPY').adj
for k in ('ASHR', 'FXI', 'MCHI'):
    x = load(k).adj; ix = x.index
    before = lambda d: ix.searchsorted(d) - 1            # last US close strictly before date d
    onor = lambda d: ix.searchsorted(d, side='right') - 1
    for lab, s0, e0 in (('last SSE session -> F+4', lambda i: onor(T[i]), lambda i: onor(T[i + 5])),
                        ('holiday only: L -> before F', lambda i: onor(T[i]), lambda i: before(T[i + 1])),
                        ('before F -> F+4', lambda i: before(T[i + 1]), lambda i: onor(T[i + 5])),
                        ('F close -> F+4', lambda i: onor(T[i + 1]), lambda i: onor(T[i + 5])),
                        ('5 US sessions before L -> L', lambda i: onor(T[i]) - 5, lambda i: onor(T[i])),
                        ('F close -> F+19', lambda i: onor(T[i + 1]), lambda i: onor(T[i + 20]))):
        y, e = {}, {}
        for i in L:
            if T[i] < ix[0] + pd.Timedelta(days=15) or i + 20 >= n: continue
            p, q = s0(i), e0(i); y[T[i + 1].year] = x.iloc[q] / x.iloc[p] - 1.001; e[T[i + 1].year] = y[T[i + 1].year] - (SP[ix[q]] / SP[ix[p]] - 1)
        y = pd.Series(y); o = y[y.index >= 2015]
        print(f'{k:5s}{lab:30s} all {d1(y)} | 2015+ {d1(o)} | minus SPY {d1(e)}')

print('\n=== index grid: buy at L-a, sell at F+b-1; mean % and years up  [IS | OOS]')
AA, BB = (0, 1, 2, 3, 4, 5, 7), (1, 3, 5, 7, 10)
for a in AA:
    o = []
    for b in BB:
        y = pd.Series(win(-a, b)); i_, o_ = y[y.index < 2015], y[y.index >= 2015]
        o.append(f'F+{b - 1}: {i_.mean() * 100:+.1f} {(i_ > 0).sum()}/{len(i_)} | {o_.mean() * 100:+.1f} {(o_ > 0).sum()}/{len(o_)}')
    print(f'L-{a}  ' + '   '.join(o))
lr = np.log(c).values   # best-of-grid p: pretend a random session of the same year is L
def best(ii): return max(((x := lr[ii + b] - lr[ii - a]).mean() / x.std(ddof=1) * len(x) ** .5) for a in AA for b in BB)
pool = {y: np.where((yr == y) & (np.arange(n) > 10) & (np.arange(n) < n - 12))[0] for y in range(1998, 2027)}
for q, ys, idx in (('all', range(1998, 2027), L), ('OOS', range(2015, 2027), L[-12:])):
    rb = best(idx); dr = [best(np.array([rng.choice(pool[y]) for y in ys])) for _ in range(5000)]
    print(f'{q}: best grid t {rb:.1f}, p = {np.mean(np.array(dr) >= rb):.4f}')

print('\n=== ETFs 2015+: buy the US close on date L-a, sell the US close on date F+4; net 10 bp')
for k in ('ASHR', 'KBA', 'ASHS', 'CNXT', 'FXI', 'MCHI'):
    x = load(k).adj; ix = x.index; at = lambda d: ix.searchsorted(d, side='right') - 1
    for a in (1, 2, 3, 4, 5):
        y = {T[i + 1].year: x.iloc[at(T[i + 5])] / x.iloc[at(T[i - a])] - 1.001 for i in L if T[i - a] > ix[0] and T[i].year >= 2015}
        e = {T[i + 1].year: y[T[i + 1].year] - SP[ix[at(T[i + 5])]] / SP[ix[at(T[i - a])]] + 1 for i in L if T[i + 1].year in y}
        print(f'{k:5s}L-{a}: {d1(y)} | minus SPY {d1(e)}', '| ' + ' '.join(f'{v * 100:+.0f}' for v in y.values()) if a == 3 else '')
x = load('ASHR').adj; ix = x.index; at = lambda d: ix.searchsorted(d, side='right') - 1; fx = load('CNY=X').close
print('\n=== where the index gain goes, L-3 -> F+4, 2015+: index / ASHR / yuan vs USD %')
for i in L[-12:]:
    p, q = T[i - 3], T[i + 5]; fa = lambda d: fx.iloc[fx.index.searchsorted(d, side='right') - 1]
    print(q.year, p.date(), q.date(), f'{(c[q] / c[p] - 1) * 100:+.1f} / {(x.iloc[at(q)] / x.iloc[at(p)] - 1) * 100:+.1f} / {(fa(p) / fa(q) - 1) * 100:+.1f}')

print('\n=== ASHS (CSI 500 small caps) L-3 -> F+4: luck, outliers, liquidity')
q_ = json.load(open(f'{P}/ASHS.json'))['chart']['result'][0]; vol = pd.Series(q_['indicators']['quote'][0]['volume'], pd.to_datetime(q_['timestamp'], unit='s').normalize()).fillna(0)
raw = load('ASHS'); dv = (vol.reindex(raw.index) * raw.close); print('median $ volume/day by year', {int(k): int(v) for k, v in dv.groupby(dv.index.year).median().items()}, '| last 60 sessions', int(dv.tail(60).median()), '| zero-volume days in last year', int((dv.tail(252) == 0).sum()))
for k in ('ASHS', 'ASHR'):
    x = load(k).adj; ix = x.index; at = lambda d: ix.searchsorted(d, side='right') - 1
    f = lambda i: x.iloc[at(T[i + 5])] / x.iloc[at(T[i - 3])] - 1.001
    real = np.array([f(i) for i in L[-12:]]); s = np.sort(real)
    # same Shanghai-session window at random dates; plus the US sessions the week-long closure adds
    dr = np.zeros((4000, 12)); 
    for j, i in enumerate(L[-12:]):
        w = at(T[i + 5]) - at(T[i - 3]); y0 = np.where((ix.year == T[i + 1].year) & (np.arange(len(ix)) + w < len(ix)))[0]; g_ = x.values[y0 + w] / x.values[y0] - 1.001; dr[:, j] = rng.choice(g_, 4000)
    print(f'{k}: mean {real.mean() * 100:+.2f}% less best 1 {s[:-1].mean() * 100:+.2f}% less best 2 {s[:-2].mean() * 100:+.2f}% | random window same length and year {dr.mean() * 100:+.2f}%, p {(dr.mean(1) >= real.mean()).mean():.3f} | 2015-20 {real[:6].mean() * 100:+.2f}% 2021-26 {real[6:].mean() * 100:+.2f}%')
a = load('ASHS').adj; b = load('ASHR').adj; ix = a.index.intersection(b.index); at = lambda d: ix.searchsorted(d, side='right') - 1
show_ = {T[i + 1].year: (a[ix[at(T[i + 5])]] / a[ix[at(T[i - 3])]]) - (b[ix[at(T[i + 5])]] / b[ix[at(T[i - 3])]]) for i in L[-12:]}
print('ASHS minus ASHR', d1(show_), {k: round(float(v) * 100, 1) for k, v in show_.items()})
m = {T[i + 1].year: a[ix[at(T[i])]] / a[ix[at(T[i - 3])]] - 1 for i in L[-12:]}; h = {T[i + 1].year: a[ix[at(T[i + 1]) - 1]] / a[ix[at(T[i])]] - 1 for i in L[-12:]}; p_ = {T[i + 1].year: a[ix[at(T[i + 5])]] / a[ix[at(T[i + 1]) - 1]] - 1 for i in L[-12:]}
print('ASHS before the holiday', d1(m), '| during', d1(h), '| after reopening', d1(p_))

print('\n=== small vs large on the indexes, L-3 -> F+4 (Eastmoney CSI 500 / 1000 / 300, 2005+; 2005-14 precedes ASHS)')
def em(k):
    v = [z.split(',') for z in json.load(open(f'{P}/em_{k}.json', encoding='utf-8'))['data']['klines']]
    return pd.Series([float(z[2]) for z in v], pd.to_datetime([z[0] for z in v]))
C = {k: em(k) for k in ('csi500', 'csi1000', 'csi300')}; C['SZ Comp'] = load('399106.SZ').close
print({k: (str(v.index[0].date()), str(v.index[-1].date()), len(v)) for k, v in C.items()})
def ww(s, a, z): return {T[i + 1].year: s[T[i + z]] / s[T[i + a]] - 1 for i in L if all(T[i + q] in s.index for q in (a, z))}
def two(lab, y):
    y = pd.Series(y); print(f'{lab:32s} to 2014 {d1(y[y.index < 2015])} | 2015+ {d1(y[y.index >= 2015])}')
for k in C: two(k, ww(C[k], -3, 5))
for k in ('csi500', 'csi1000'):
    for lab, a, z in (('L-3 -> F+4', -3, 5), ('L-3 -> L', -3, 0), ('L -> F+4', 0, 5)):
        p, q = ww(C[k], a, z), ww(C['csi300'], a, z); two(f'{k} minus csi300 {lab}', {y: p[y] - q[y] for y in p if y in q})
p, q = ww(C['csi500'], -3, 5), ww(C['csi300'], -3, 5); print('csi500 minus csi300 by year', {y: round(float(p[y] - q[y]) * 100, 1) for y in p if y in q})
j = pd.DataFrame({'s': C['csi500'], 'l': C['csi300']}).dropna()
for lab, s in (('csi500', j.s), ('csi500 minus csi300', None)):
    f = (j.s.shift(-8) / j.s - 1) - (0 if s is not None else (j.l.shift(-8) / j.l - 1)); real = pd.Series(p) - (0 if s is not None else pd.Series(q))
    for a_, b_ in ((2005, 2014), (2015, 2026)):
        rr = real[(real.index >= a_) & (real.index <= b_)].dropna(); dr = np.stack([rng.choice(f[f.index.year == y].dropna().values, 20000) for y in rr.index]).mean(0)
        print(f'{lab} {a_}-{b_}: {rr.mean() * 100:+.2f}% vs random window {dr.mean() * 100:+.2f}%, p {(dr >= rr.mean()).mean():.4f}')
