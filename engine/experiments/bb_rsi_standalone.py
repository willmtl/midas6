"""Standalone Bollinger lower band + low RSI dip buy, no options.
Entry: close < BB(20,2) lower band and RSI14 < X at the close; bought at that close (k=0) or the next one (k=1).
Exit at the first close where the rule holds (mid: close > SMA20; rsi50: RSI14 > 50; d5 / d10: after 5 / 10 sessions),
20 sessions max. 10 bp a side.
A) Top 500 US stocks/ETFs by dollar volume each January (Polygon grouped, delisted included, as stock_factors.py),
   entries only in a ticker's member year. Book: S equal slots of 1/S equity, lowest RSI first when more signals than
   free slots, idle cash earns 0. A2: every signal taken (equal share of all open trades, or 1/max(10, n) each), and
   breadth trigger: SPY for 10 sessions after >= X% of the universe signals. vs SPY and the equal-weight universe. 2021+ only.
B) Single index, all in or cash (TradingView closes, split- not dividend-adjusted, cash earns 0), vs buy and hold.
Columns: all | 2021-2023 | 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/bb_rsi_standalone.py"""
import numpy as np
import pandas as pd
from engine import data, tv
from engine.indicators import rsi
from engine.experiments.auditor_scan import prices

TOP, COST, MAXH = 500, 1e-3, 20
EXITS = {'mid': lambda c, r, m, i: c > m, 'rsi50': lambda c, r, m, i: r > 50, 'd5': lambda c, r, m, i: i >= 5,
         'd10': lambda c, r, m, i: i >= 10}


def members(year):
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


def signals(c, th):   # bool Series; th None = BB only, ('rsi', x) = RSI only
    r, m, sd = rsi(c), c.rolling(20).mean(), c.rolling(20).std()
    bb = c < m - 2 * sd
    return (r < th[1]) if isinstance(th, tuple) else bb if th is None else bb & (r < th), r, m


def trades(c, sig, r, m, ex, k, lo, hi):
    """[(entry date, rsi at signal, daily return Series incl. costs)], one trade at a time, signals in [lo, hi]."""
    out, i, n, v = [], 0, len(c), c.values
    while i < n:
        if sig.iloc[i] and lo <= c.index[i] <= hi and i + k < n - 1:
            e = i + k; j = e + 1
            while j < n - 1 and j - e < MAXH and not EXITS[ex](v[j], r.iloc[j], m.iloc[j], j - e):
                j += 1
            ret = pd.Series(v[e + 1:j + 1] / v[e:j] - 1, c.index[e + 1:j + 1])
            ret.iloc[0] -= COST; ret.iloc[-1] -= COST
            out.append((c.index[e], r.iloc[i], ret)); i = j
        i += 1
    return out


def book(T, S, idx):
    """daily return of S slots; T = [(entry, rsi, ret)]; a slot is held from the entry close to the exit close."""
    by = {}
    for t in T:
        by.setdefault(t[0], []).append(t)
    held, out = [], pd.Series(0.0, idx)
    for d in idx:
        out[d] = sum(t[2].get(d, 0.0) for t in held) / S
        held = [t for t in held if t[2].index[-1] > d]
        free = S - len(held)
        held += sorted(by.get(d, []), key=lambda t: t[1])[:max(free, 0)]
    return out


def st(x):
    x = x.dropna()
    eq = (1 + x).cumprod(); yrs = len(x) / 252
    return f"{(eq.iloc[-1] ** (1 / yrs) - 1) * 100:6.1f}% / {x.mean() / x.std() * 252 ** .5 if x.std() else 0:5.2f} / {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:6.1f}"


IS, OOS = slice('2021-01-01', '2023-12-31'), slice('2024-01-01', None)
three = lambda x: f"{st(x)} | {st(x[IS])} | {st(x[OOS])}"

print('A) top 500 by dollar volume, point in time. loading...')
U = {}
for y in range(2021, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue   # need a year of history; ticker reused or gone by February: skip
        U[(tk, y)] = b.adj_close
print('loaded', len(U), 'ticker-years')
idx = pd.DatetimeIndex(sorted(set().union(*[s.index for s in U.values()]))).intersection(pd.date_range('2021-01-01', '2100'))
spy = data.bars('SPY', start='2020-01-01').adj_close.pct_change().reindex(idx)
ew = pd.concat([s.pct_change()[str(k[1])] for k, s in U.items()], axis=1).reindex(idx).mean(axis=1)
print('all | 2021-2023 | 2024+   CAGR / Sharpe / max DD')
print(f"  {'SPY buy and hold':40s} {three(spy)}")
print(f"  {'equal-weight universe':40s} {three(ew)}")


def run_a(th, ex, k, S, label):
    T = []
    for (tk, y), c in U.items():
        sig, r, m = signals(c, th)
        T += trades(c, sig, r, m, ex, k, pd.Timestamp(f'{y}-01-01'), pd.Timestamp(f'{y}-12-31'))
    p = np.array([(1 + t[2]).prod() - 1 for t in T]) * 100
    b = book(T, S, idx)
    print(f"  {label:40s} {three(b)} || {len(p)} trades {p.mean():+.2f}%/trade t {p.mean() / p.std() * len(p) ** .5:+.1f} "
          f"win {np.mean(p > 0) * 100:.0f}% hold {np.mean([len(t[2]) for t in T]):.1f}d")


for th in (30, 35, 25):
    for ex in EXITS:
        run_a(th, ex, 0, 10, f"BB & RSI<{th}, exit {ex}, 10 slots")
for th, lab in ((None, 'BB only'), (('rsi', 30), 'RSI<30 only')):
    run_a(th, 'mid', 0, 10, f"{lab}, exit mid, 10 slots")
run_a(30, 'mid', 1, 10, 'BB & RSI<30, exit mid, next close entry')
run_a(30, 'mid', 0, 20, 'BB & RSI<30, exit mid, 20 slots')
run_a(30, 'mid', 0, 5, 'BB & RSI<30, exit mid, 5 slots')

# The 10-slot book fills on the first signals of a selloff; the per-trade mean is carried by mass-signal capitulation
# days (up to 166 signals at once) it has no room for. Two books that take every signal, and breadth as the trigger.
print('\nA2) every signal taken | all | 2021-2023 | 2024+')
for th in (25, 30, 35):
    S, L, T = [], [], {}
    for (tk, y), c in U.items():
        sig, r, m = signals(c, th)
        S.append(sig[str(y)].rename(tk)); L.append(c[str(y)].notna().rename(tk))
        for ex in ('mid', 'd5', 'd10'):
            T.setdefault(ex, []).extend(trades(c, sig, r, m, ex, 0, pd.Timestamp(f'{y}-01-01'), pd.Timestamp(f'{y}-12-31')))
    for ex, tt in T.items():
        R = pd.concat([t[2].rename(i) for i, t in enumerate(tt)], axis=1).reindex(idx); n = R.notna().sum(axis=1)
        print(f"  {f'BB & RSI<{th} {ex}, equal share of all open':40s} {three(R.mean(axis=1).fillna(0))} || in market {(n > 0).mean() * 100:.0f}%")
        print(f"  {f'BB & RSI<{th} {ex}, 1/max(10, n) each':40s} {three((R.sum(axis=1) / n.clip(lower=10)).fillna(0))}")
    S = pd.concat(S, axis=1).T.groupby(level=0).max().T.reindex(idx).fillna(False)
    L = pd.concat(L, axis=1).T.groupby(level=0).max().T.reindex(idx).fillna(False)
    frac = S.sum(axis=1) / L.sum(axis=1) * 100   # % of the universe signalling that day
    for X in (2, 5, 10):
        on = pd.Series(0, idx)
        for d in frac[frac >= X].index:
            on.iloc[idx.get_loc(d) + 1: idx.get_loc(d) + 11] = 1
        print(f"  {f'>= {X}% of universe BB & RSI<{th}: SPY 10d':40s} {three(spy * on)} || {(frac >= X).sum()} days, in market {on.mean() * 100:.0f}%")

print('\nB) single index, all in on a signal, cash otherwise | all | 2021-2023 | 2024+   CAGR / Sharpe / DD')
for tk in ('SP:SPX', 'NASDAQ:NDX', 'AMEX:SPY', 'NASDAQ:QQQ', 'AMEX:IWM'):
    c = tv.bars(tk, 'D').close; c.index = c.index.normalize(); c = c['2020-06-01':]   # warm-up before 2021
    h = lambda x: three(x['2021-01-01':])
    print(tk)
    print(f"  {'buy and hold':28s} {h(c.pct_change())}")
    for th in (30, 35):
        for ex in ('mid', 'rsi50', 'd10'):
            sig, r, m = signals(c, th)
            T = trades(c, sig, r, m, ex, 0, pd.Timestamp('2021-01-01'), c.index[-1])
            x = book(T, 1, c.index)
            print(f"  {f'BB & RSI<{th} exit {ex}':28s} {h(x)} || {len(T)} trades, in market {(x['2021':] != 0).mean() * 100:.0f}%")
