"""SSE Composite (000001.SS, Yahoo daily 1997-07+): which patterns would have helped investing in China, and do they carry
to what a US account can buy (ASHR A-shares, FXI / MCHI offshore)? Trend, calendar, dip buying, volume, US lead.
IS = through 2014, OOS = 2015+. Index is price only (no dividends, ~2%/yr missing); ETFs are dividend-adjusted, USD.
Index rule: signal at close t, filled at close t+1. ETF rule: SSE closes ~03:00 ET, so signal t is filled at the ETF's
close the same date. 10 bp per switch, cash earns 0. Data: engine/.cache/sse/*.json (Yahoo v8 chart).
  python -I engine/experiments/sse_patterns.py engine/.cache/sse"""
import json, sys
import numpy as np
import pandas as pd

P = sys.argv[1]
rng = np.random.default_rng(0)


def load(s):
    r = json.load(open(f'{P}/{s}.json'))['chart']['result'][0]
    q = r['indicators']['quote'][0]
    ix = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).normalize()
    d = pd.DataFrame({k: q[k] for k in ('open', 'high', 'low', 'close', 'volume')}, index=ix)
    d['adj'] = r['indicators']['adjclose'][0]['adjclose']
    return d[~d.index.duplicated(keep='last')].dropna(subset=['close'])


S = load('000001.SS')
E = {k: load(k) for k in ('ASHR', 'FXI', 'MCHI', 'SPY')}
c = S.close; r = c.pct_change(); IS, OOS = slice(None, '2014'), slice('2015', None)
gap = pd.Series(S.index, S.index).diff().dt.days
print('SSE', S.index[0].date(), S.index[-1].date(), len(S), 'sessions; per year min/max', S.groupby(S.index.year).size().iloc[1:-1].agg(['min', 'max']).tolist())
print('biggest moves:', {str(k.date()): round(v * 100, 1) for k, v in r[r.abs().nlargest(6).index].items()})
print('zero-volume days', int((S.volume.fillna(0) == 0).sum()), '| gaps > 12 days:', [(str(k.date()), int(v)) for k, v in gap[gap > 12].items()])
print('last 5 closes', c.tail(5).round(1).to_dict())


def st(x):
    x = x.dropna()
    if len(x) < 60: return 'n/a'
    e = (1 + x).cumprod()
    return f"{(e.iloc[-1] ** (244 / len(x)) - 1) * 100:+6.1f}% Sh {x.mean() / x.std() * 244 ** .5:5.2f} DD {(e / e.cummax().clip(lower=1) - 1).min() * 100:4.0f}%"


def run(pos, ret, lag):
    p = pos.astype(float).shift(lag).reindex(ret.index).fillna(0)
    return p * ret - p.diff().abs().fillna(0) * .001, p


print('\n=== 0. Buy and hold: CAGR, Sharpe, max drawdown')
print('SSE      all', st(r), '| IS', st(r[IS]), '| OOS', st(r[OOS]))
for k, d in E.items(): x = d.adj.pct_change(); print(f'{k:8s} all', st(x), '| 2015+', st(x[OOS]), d.index[0].date())
print('by year %:', (c.resample('YE').last().pct_change() * 100).round(0).dropna().astype(int).set_axis(range(1998, S.index[-1].year + 1)).to_dict())

print('\n=== 1. Trend rules (long or cash)  [IS | OOS | time invested | switches/yr]')
ma = lambda n: c.rolling(n).mean()
sig = {f'close>MA{n}': c > ma(n) for n in (20, 50, 100, 150, 200, 250)}
sig |= {f'{n}d return>0': c > c.shift(n) for n in (20, 60, 120, 250)}
sig |= {f'MA{a}>MA{b}': ma(a) > ma(b) for a, b in ((10, 50), (20, 100), (50, 200))}
hi = c.rolling(120).max(); lo = c.rolling(60).min()
don = pd.Series(np.where(c >= hi, 1., np.where(c <= lo, 0., np.nan)), c.index).ffill().fillna(0) > 0
sig['breakout 120d high, exit 60d low'] = don
v20 = r.rolling(20).std()
sig['20d vol < 1y median'] = v20 < v20.rolling(244).median()
sig['MA200 and low vol'] = sig['close>MA200'] & sig['20d vol < 1y median']
res = {}
for k, s in sig.items():
    x, p = run(s, r, 2); x = x.iloc[252:]; p = p.iloc[252:]; res[k] = x
    print(f"{k:33s} {st(x[IS])} | {st(x[OOS])} | {p.mean() * 100:3.0f}% | {p.diff().abs().sum() / len(p) * 244:4.1f}")
b = r.iloc[252:]; print(f"{'buy and hold, same span':33s} {st(b[IS])} | {st(b[OOS])}")
R = pd.DataFrame(sig).astype(float).shift(2).iloc[252:]; rr = r.iloc[252:]
shp = lambda x: x.mean(0) / x.std(0) * 244 ** .5
for lab, w in (('IS', IS), ('OOS', OOS)):   # rotate the signals in time: same exposure and clustering, no timing skill
    a, z = R[w].values, rr[w].values
    real = shp(a * z[:, None]); mx = []; ind = []
    for _ in range(1000):
        s_ = shp(np.roll(a, rng.integers(60, len(a) - 60), 0) * z[:, None]); mx.append(np.nanmax(s_)); ind.append(s_)
    pv = (np.array(ind) >= real).mean(0)
    print(f'{lab} timing p-values (rotation):', {k: round(float(q), 3) for k, q in zip(R, pv)}, '| best of all, p =', round(float((np.array(mx) >= real.max()).mean()), 3))

print('\n=== 2. The same rules on ETFs, signal from SSE [ETF 2015+]')
for e in ('ASHR', 'FXI', 'MCHI'):
    x = E[e].adj.pct_change()
    print(f"-- {e:30s} hold {st(x[OOS])}")
    for k in ('close>MA50', 'close>MA100', 'close>MA200', 'close>MA250', '60d return>0', '120d return>0', '250d return>0', 'MA20>MA100', 'MA50>MA200', 'breakout 120d high, exit 60d low'):
        s = sig[k].astype(float).reindex(sig[k].index.union(x.index)).ffill().reindex(x.index).fillna(0)
        y, _ = run(s, x, 1); print(f"   {k:30s} {st(y[OOS])}")

print('\n=== 3. Month of year: mean %, share up  [IS | OOS]')
m = c.resample('ME').last().pct_change().dropna(); m = m[m.index <= S.index[-1]]
for i in range(1, 13):
    a, z = m[IS], m[OOS]; a = a[a.index.month == i]; z = z[z.index.month == i]
    print(f"{i:2d}  {a.mean() * 100:+5.1f} {(a > 0).mean() * 100:3.0f}% n{len(a)} | {z.mean() * 100:+5.1f} {(z > 0).mean() * 100:3.0f}% n{len(z)}")


def ev(mask, h, lab, ret=None):
    f = (c.shift(-h) / c - 1); o = []
    for w in (IS, OOS):
        y = f[w][mask[w].fillna(False)].dropna(); base = f[w].dropna()
        # non-overlapping events for the t-stat
        keep = []; last = None
        for t in y.index:
            i = c.index.get_loc(t)
            if last is None or i - last >= h: keep.append(t); last = i
        z = y[keep]
        t_ = (z.mean() - base.mean()) / (z.std() / len(z) ** .5) if len(z) > 3 else np.nan
        o.append(f"{z.mean() * 100:+5.2f} med {z.median() * 100:+5.2f} up {(z > 0).mean() * 100:3.0f}% n{len(z):4d} (any day {base.mean() * 100:+5.2f}) t {t_:+4.1f}")
    print(f"{lab:38s} {o[0]} | {o[1]}")


print('\n=== 4. Calendar events: next return %, [IS | OOS]')
ix = pd.Series(S.index, S.index); rem = ix.groupby([ix.dt.year, ix.dt.month]).cumcount(ascending=False); nth = ix.groupby([ix.dt.year, ix.dt.month]).cumcount()
tom = pd.Series(((nth <= 2) | (rem <= 0)).values, S.index)
for lab, w in (('IS', IS), ('OOS', OOS)):
    print(f"turn of month (last + first 3 days) {lab}: {r[w][tom[w]].mean() * 1e4:+.1f} bp/day vs {r[w][~tom[w]].mean() * 1e4:+.1f}; t {(r[w][tom[w]].mean() - r[w][~tom[w]].mean()) / np.sqrt(r[w][tom[w]].var() / tom[w].sum() + r[w][~tom[w]].var() / (~tom[w]).sum()):+.1f}")
    print(f"weekday Mon..Fri {lab} bp:", (r[w].groupby(r[w].index.dayofweek).mean() * 1e4).round(1).tolist())
ng = gap.shift(-1) >= 6   # last session before a week-long holiday
cny = ng & S.index.month.isin([1, 2]); nat = ng & S.index.month.isin([9, 10])
for lab, k in (('Lunar New Year', cny), ('National Day', nat)):
    d = np.where(k)[0]; print(lab, 'holidays found', len(d))
    for a, z, t in ((-10, 0, '10 sessions before'), (-5, 0, '5 sessions before'), (0, 5, '5 sessions after'), (0, 20, '20 sessions after')):
        y = pd.Series({S.index[i]: c.iloc[i + z] / c.iloc[i + a] - 1 for i in d if i + a >= 0 and i + z < len(c)})
        print(f"   {t:20s} IS {y[IS].mean() * 100:+5.2f}% up {(y[IS] > 0).mean() * 100:3.0f}% n{len(y[IS])} | OOS {y[OOS].mean() * 100:+5.2f}% up {(y[OOS] > 0).mean() * 100:3.0f}% n{len(y[OOS])}")

print('\n=== 5. Dips and surges: next return %, t = vs any day')
d_ = c.diff(); up = d_.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean(); dn = (-d_.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean(); rsi2 = 100 * up / (up + dn)
dd = c / c.rolling(244).max() - 1; vr = S.volume.replace(0, np.nan).rolling(5).mean() / S.volume.replace(0, np.nan).rolling(120).mean(); r20 = c.pct_change(20)
for h in (5, 20):
    ev(r < -.03, h, f'day < -3%, next {h}d'); ev(r > .03, h, f'day > +3%, next {h}d'); ev(rsi2 < 10, h, f'RSI2 < 10, next {h}d')
    ev((rsi2 < 10) & (c > ma(200)), h, f'RSI2 < 10 above MA200, next {h}d')
ev(r20 < -.10, 20, '20d drop > 10%, next 20d'); ev(r20 > .10, 20, '20d rise > 10%, next 20d')
for h in (60, 244): ev(dd < -.25, h, f'> 25% below 1y high, next {h}d'); ev(dd > -.03, h, f'within 3% of 1y high, next {h}d')
ev((vr > 1.8) & (r20 > 0), 60, 'volume 1.8x, rising, next 60d'); ev(vr < .6, 60, 'volume < 0.6x, next 60d')

print('\n=== 6. Night vs day, and US lead')
on = S.open / c.shift(1) - 1; idr = c / S.open - 1
for lab, w in (('IS', IS), ('OOS', OOS)): print(f"{lab}: overnight {on[w].mean() * 1e4:+.1f} bp/day, open to close {idr[w].mean() * 1e4:+.1f}")
for k in ('ASHR', 'FXI'):
    d = E[k]; j = pd.DataFrame({'sse': r, 'gap': d.open / d.close.shift(1) - 1, 'day': d.close / d.open - 1, 'nxt': d.adj.pct_change().shift(-1)}).dropna()
    for lab, w in (('IS', IS), ('OOS', OOS)): print(f"{k} {lab}: corr of SSE day with ETF open gap {j[w].sse.corr(j[w].gap):+.2f}, US session after {j[w].sse.corr(j[w].day):+.3f}, next day {j[w].sse.corr(j[w].nxt):+.3f} n{len(j[w])}")
us = E['SPY'].adj.pct_change(); u = us.reindex(us.index.union(S.index)).ffill().shift(1).reindex(S.index)
for lab, w in (('IS', IS), ('OOS', OOS)): print(f"SPY last session vs SSE {lab}: overnight gap corr {u[w].corr(on[w]):+.2f}, open to close {u[w].corr(idr[w]):+.3f}")

print('\n=== 7. Today')
print(S.index[-1].date(), f"close {c.iloc[-1]:.0f}", {f'MA{n}': round(float(ma(n).iloc[-1])) for n in (20, 50, 100, 200, 250)}, f"1y high dist {dd.iloc[-1] * 100:.1f}% rsi2 {rsi2.iloc[-1]:.0f} vol ratio {vr.iloc[-1]:.2f} 20d {r20.iloc[-1] * 100:+.1f}%", {k: bool(s.iloc[-1]) for k, s in sig.items()})
