"""Intraday chart states at the close vs QQQ's next day, 2020-03..2026 (RESEARCH_LOG TODO 2026-12-21 after the Yahoo 1h/4h
test, items 1 and 3; untested idea 6a/6b). Polygon 5-min regular-hours bars (raw) resampled to 30m / 1h / 4h (9:30-13:30,
13:30-16:00). Features at the day's last bar (and at the 15:45 state the bot sees: bars through 15:45): RSI14, RSI > 70 / < 30,
MACD hist > 0 / rising / fading from + / turning from -, close vs EMA20, last bar return, down bars in a row, close location in
the bar; plus VWAP distance, last-hour volume share, opening-range (first 30m) position. Targets: next close/close, next gap
(open / close), next open->close. Binary features: mean on minus off; continuous: top minus bottom quintile (cut points from the
first half). Halves split at the middle session. Pass = same sign, |t| > 2 in both halves AND Benjamini-Hochberg q < 0.10 over
all tests (pooled p). Also: (a) intraday momentum (first 30 min return incl. overnight vs last 30 min, Gao-Han-Li-Zhou 2018),
(b) overnight vs intraday split of QQQ returns.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/intraday_states_2020.py"""
import os
import numpy as np
import pandas as pd
from math import erf, sqrt
from engine import data

q = data.bars('QQQ', '2020-03-01')
days = q.index[q.index >= '2020-03-02']
B = pd.concat([data.bars_5m('QQQ', d.date()) for d in days])
B = B[(B.index.time >= pd.Timestamp('09:30').time()) & (B.index.time < pd.Timestamp('16:00').time())]
B['day'] = B.index.tz_localize(None).normalize() if B.index.tz is None else B.index.tz_convert('America/New_York').tz_localize(None).normalize()
out = [f"5-min bars {len(B)}, sessions {B.day.nunique()} ({B.day.min().date()}..{B.day.max().date()})"]


def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n).mean(); v = (-d.clip(upper=0)).ewm(alpha=1 / n).mean()
    return 100 - 100 / (1 + u / v)


def bars_of(rule, upto=None):
    b = B if upto is None else B[B.index.time <= pd.Timestamp(upto).time()]
    if rule == '4h':
        k = np.where(b.index.time < pd.Timestamp('13:30').time(), 0, 1)
        g = b.groupby([b.day, k])
        r = g.agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'), close=('close', 'last'), volume=('volume', 'sum'))
        r.index = r.index.get_level_values(0); return r
    r = b.groupby('day').resample(rule, origin='start_day', offset='9h30min').agg(
        {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
    r.index = r.index.get_level_values(0); return r


def feats(b):
    c = b.close; m = c.ewm(span=12).mean() - c.ewm(span=26).mean(); h = m - m.ewm(span=9).mean(); r = rsi(c)
    dn = (c.diff() < 0).astype(int); run = dn.groupby((dn == 0).cumsum()).cumsum()
    f = pd.DataFrame({'rsi': r, 'rsi>70': r > 70, 'rsi<30': r < 30, 'macd>0': h > 0, 'macd rising': h.diff() > 0,
                      'macd fading from +': (h > 0) & (h.diff() < 0), 'macd turning from -': (h < 0) & (h.diff() > 0),
                      'close vs ema20': c / c.ewm(span=20).mean() - 1, 'last bar ret': c.pct_change(), 'down bars in row': run,
                      'close loc': (c - b.low) / (b.high - b.low).replace(0, np.nan)}, index=b.index)
    return f.groupby(level=0).last()


day = B.groupby('day')
pv = (B.close * B.volume).groupby(B.day).cumsum() / B.volume.groupby(B.day).cumsum()
extra = pd.DataFrame({'vwap dist': (B.close / pv - 1).groupby(B.day).last(),
                      'last hour vol share': B.volume[B.index.time >= pd.Timestamp('15:00').time()].groupby(B.day[B.index.time >= pd.Timestamp('15:00').time()]).sum() / day.volume.sum()})
orng = B[B.index.time < pd.Timestamp('10:00').time()].groupby(B.day[B.index.time < pd.Timestamp('10:00').time()]).agg(h=('high', 'max'), l=('low', 'min'))
extra['opening range pos'] = (day.close.last() - orng.l) / (orng.h - orng.l).replace(0, np.nan)
st = {}
for tf in ('30min', '1h', '4h'):
    st[f'{tf} close'] = feats(bars_of(tf)).join(extra)
    st[f'{tf} 15:45'] = feats(bars_of(tf, '15:44'))
c, o = q.close.reindex(sorted(B.day.unique())), q.open.reindex(sorted(B.day.unique()))
T = pd.DataFrame({'next c/c': c.shift(-1) / c - 1, 'next gap': o.shift(-1) / c - 1, 'next o->c': c.shift(-1) / o.shift(-1) - 1}) * 100
mid = T.index[len(T) // 2]
pnorm = lambda t: 1 - erf(abs(t) / sqrt(2))                     # two-sided normal p


def tstat(a, b):
    a, b = a.dropna(), b.dropna()
    if len(a) < 20 or len(b) < 20:
        return np.nan, np.nan
    d = a.mean() - b.mean(); return d, d / np.sqrt(a.var() / len(a) + b.var() / len(b))


rows = []
for name, F in st.items():
    F = F.reindex(T.index)
    for f in F.columns:
        x = F[f]
        for tg in T.columns:
            y = T[tg]; r = dict(state=name, feature=f, target=tg)
            if x.dtype == bool:
                cut = None
            else:
                h1 = x[x.index < mid].dropna(); cut = (h1.quantile(.2), h1.quantile(.8))
            for lab, sel in (('h1', T.index < mid), ('h2', T.index >= mid), ('all', T.index == T.index)):
                xs, ys = x[sel], y[sel]
                on, off = (ys[xs == True], ys[xs == False]) if cut is None else (ys[xs >= cut[1]], ys[xs <= cut[0]])
                r[lab], r[f't {lab}'] = tstat(on, off); r[f'n {lab}'] = len(on.dropna())
            rows.append(r)
R = pd.DataFrame(rows).dropna(subset=['t all'])
R['p'] = R['t all'].map(pnorm)
R = R.sort_values('p'); m = len(R); R['bh'] = (R.p * m / np.arange(1, m + 1))[::-1].cummin()[::-1].clip(upper=1)
R['pass'] = (np.sign(R.h1) == np.sign(R.h2)) & (R['t h1'].abs() > 2) & (R['t h2'].abs() > 2) & (R.bh < .10)
out.append(f"\nhalves split {mid.date()}; tests {m}; pass (both halves |t|>2, same sign, BH q<0.10): {int(R['pass'].sum())}")
out.append(f"single-half |t|>2 hits: h1 {(R['t h1'].abs() > 2).sum()}, h2 {(R['t h2'].abs() > 2).sum()} (expected by chance ~{0.0455 * m:.0f} each)")
out.append(f"both halves |t|>2 same sign (before BH): {int(((np.sign(R.h1) == np.sign(R.h2)) & (R['t h1'].abs() > 2) & (R['t h2'].abs() > 2)).sum())}")
cols = ['state', 'feature', 'target', 'h1', 't h1', 'h2', 't h2', 'all', 'n all', 'bh', 'pass']
out.append("\nTop 25 by pooled p (effect = on minus off / top minus bottom quintile, pts of %):")
out.append(R[cols].head(25).round(3).to_string(index=False))

# (a) intraday momentum: first 30 min return (prior close -> 10:00) vs last 30 min (15:30 -> 16:00)
px = lambda t, col: B[B.index.time == pd.Timestamp(t).time()].set_index('day')[col]
r1 = (px('09:55', 'close') / c.shift(1).reindex(px('09:55', 'close').index) - 1) * 100
r12 = (px('15:25', 'close') / px('15:00', 'open') - 1) * 100
rl = (B[B.index.time >= pd.Timestamp('15:30').time()].groupby('day').close.last() / px('15:30', 'open') - 1) * 100
M = pd.DataFrame({'r1': r1, 'r12': r12, 'rl': rl}).dropna()
out.append("\n(a) intraday momentum, last 30 min return (%) on first 30 min (incl. overnight) and 15:00-15:30:")
for lab, s in (('all', M), ('h1', M[M.index < mid]), ('h2', M[M.index >= mid])):
    b1 = np.polyfit(s.r1, s.rl, 1)[0]; cr = s.r1.corr(s.rl); t = cr * np.sqrt((len(s) - 2) / (1 - cr ** 2))
    cr2 = s.r12.corr(s.rl); t2 = cr2 * np.sqrt((len(s) - 2) / (1 - cr2 ** 2))
    sig = np.sign(s.r1) * s.rl
    out.append(f"  {lab}: n {len(s)}, beta {b1:.3f}, corr {cr:.3f} (t {t:.2f}); r12 corr {cr2:.3f} (t {t2:.2f}); "
               f"timing last 30m by sign(r1): mean {sig.mean():.3f}%/day, hit {(sig > 0).mean():.3f}, "
               f"q10/50/90 {sig.quantile([.1, .5, .9]).round(3).tolist()}")
    big = s[s.r1.abs() > s.r1.abs().quantile(.8)]
    out.append(f"     |r1| top quintile: n {len(big)}, corr {big.r1.corr(big.rl):.3f}, timing mean {(np.sign(big.r1) * big.rl).mean():.3f}%")

# (b) overnight vs intraday
on_, in_ = (o / c.shift(1) - 1).dropna(), (c / o - 1).dropna()
out.append("\n(b) overnight (close->open) vs intraday (open->close) QQQ, raw prices (dividends ignored):")
for lab, a, b_ in (('all', None, None), ('2020-23', None, '2023'), ('2024+', '2024', None)):
    x, y = on_[a:b_], in_[a:b_]; ann = lambda s: ((1 + s).prod() ** (252 / len(s)) - 1) * 100
    out.append(f"  {lab}: overnight {ann(x):.2f}%/yr (Sharpe {x.mean() / x.std() * 252 ** .5:.2f}, worst {100 * x.min():.2f}%), "
               f"intraday {ann(y):.2f}%/yr (Sharpe {y.mean() / y.std() * 252 ** .5:.2f}, worst {100 * y.min():.2f}%)")
print("\n".join(out))
_tmp = str('engine/reports/intraday_states_2020.md') + ".tmp"
open(_tmp, 'w').write("```\n" + __doc__ + "\n" + "\n".join(out) + "\n```\n")
os.replace(_tmp, 'engine/reports/intraday_states_2020.md')
