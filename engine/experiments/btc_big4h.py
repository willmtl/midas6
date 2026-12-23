"""Kushal Jain's "big candle" 4-hour BTC strategy (video y5giX413R4Q: "2500% with 19% DD", last year +200% with 47% DD), 2026-12-23.
EODHD BTC-USD / ETH-USD 1h bars resampled to 4h (UTC buckets), 2020-10..2026-12 (EODHD 1h starts there). Rules as stated:
- signal candle: body |close/open - 1| between 1% and 3%; green = long, red = short; enter half size at the next open,
  stop at the signal candle's opposite extreme (low for a long, high for a short); R = |entry - stop|.
- each half: half of it exits at entry +/- 4R, the rest rides.
- a later candle with a >1% body in the trade's direction trails the stop to its extreme (low for a long);
  if it is also a signal candle (1-3%) and only the first half is on, add the second half at the next open (same stop).
- exit on the stop (checked first within the bar; a gap through it fills at the open), or at the next open after an
  opposite signal candle, which also opens the reverse trade.
Fully loaded = 1x notional; P&L on fixed notional per tranche. Costs 5 bp a side (also 10).
Columns all | IS 2020-23 | OOS 2024+, plus long/short split, tails and buy & hold.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/btc_big4h.py"""
import numpy as np
import pandas as pd
from engine import data


def bars4h(sym):
    """EODHD 1h crypto (UTC) resampled to 4h buckets 00/04/08/12/16/20; Polygon's key here has no crypto (403)."""
    import intraday_data
    raw = data._cached(f"crypto1h/{sym}_20261223", lambda: intraday_data.fetch_1h(sym, 9).reset_index())
    raw = raw.set_index(raw.columns[0]).sort_index()
    df = raw.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
    return df.rename(columns={'open': 'o', 'high': 'h', 'low': 'l', 'close': 'c'})


def run(df, cost):
    o, h, l, c = (df[k].to_numpy() for k in 'ohlc')
    body = c / o - 1
    sig = np.where((abs(body) >= .01) & (abs(body) <= .03), np.sign(body), 0)
    pnl, trades = np.zeros(len(o)), []
    tr, d, stop, pend, cur = [], 0, 0., None, 0.   # tranches [entry, size, target or None, mark]

    def close_all(px, t):
        nonlocal tr, cur
        for e, s, _, m in tr:
            pnl[t] += s * d * (px - m) / e - s * cost
            cur += s * d * (px - e) / e - s * cost
        trades.append((d, cur))
        tr, cur = [], 0.

    for t in range(len(o)):
        if pend:                                         # act at this bar's open
            act, nd, ns = pend
            pend = None
            if act == 'flip' and tr:
                close_all(o[t], t)
            if not tr or act == 'add':
                if act != "add":
                    d = nd
                R = abs(o[t] - ns)
                if R > 0 and d * (o[t] - ns) > 0:        # stop still on the right side of the open
                    stop = ns
                    tr += [[o[t], .25, o[t] + d * 4 * R, o[t]], [o[t], .25, None, o[t]]]
                    pnl[t] -= .5 * cost
                    cur -= .5 * cost
        if not tr:
            if sig[t]:
                pend = ('enter', sig[t], h[t] if sig[t] < 0 else l[t])
            continue
        if d * ((l[t] if d > 0 else h[t]) - stop) <= 0:   # stop hit
            close_all(stop if d * (o[t] - stop) > 0 else o[t], t)
            if sig[t]:
                pend = ('enter', sig[t], h[t] if sig[t] < 0 else l[t])
            continue
        keep = []
        for x in tr:
            e, s, tg, m = x
            if tg is not None and d * ((h[t] if d > 0 else l[t]) - tg) >= 0:
                pnl[t] += s * d * (tg - m) / e - s * cost
                cur += s * d * (tg - e) / e - s * cost
            else:
                pnl[t] += s * d * (c[t] - m) / e
                x[3] = c[t]
                keep.append(x)
        tr = keep
        if not tr:
            trades.append((d, cur))
            cur = 0.
            continue
        if sig[t] == -d:
            pend = ('flip', -d, h[t] if d > 0 else l[t])
        elif d * body[t] > .01:
            stop = max(stop, l[t]) if d > 0 else min(stop, h[t])
            if sig[t] == d and sum(x[1] for x in tr) <= .5 and len({x[0] for x in tr}) == 1:
                pend = ('add', d, stop)
    return pd.Series(pnl, df.index), trades


def stats(r):
    r = r.groupby(r.index.date).sum()
    r.index = pd.to_datetime(r.index)
    eq = (1 + r).cumprod()
    yrs = len(r) / 365
    return f"CAGR {eq.iloc[-1] ** (1 / yrs) - 1:+6.1%}  Sh {r.mean() / r.std() * 365 ** .5:+.2f}  DD {(eq / eq.cummax() - 1).min():+6.1%}"


out = [__doc__.split('\n')[0]]
for sym in ('BTC-USD.CC', 'ETH-USD.CC'):
    df = bars4h(sym)
    bh = df.c.pct_change().fillna(0)
    out.append(f"\n{sym}: {len(df)} 4h bars {df.index[0]:%Y-%m-%d} .. {df.index[-1]:%Y-%m-%d}; signal candles "
               f"{((abs(df.c / df.o - 1) >= .01) & (abs(df.c / df.o - 1) <= .03)).mean():.0%} of bars")
    for lab, sl in (('all', slice(None)), ('IS 2020-23', slice(None, '2023')), ('OOS 2024+', slice('2024', None)),
                    ('2026', slice('2026', None))):
        out.append(f"  {lab:11s} B&H   {stats(bh[sl])}")
        for cost in (.0005, .001):
            p, T = run(df[sl], cost)
            out.append(f"  {lab:11s} {cost * 1e4:.0f}bp  {stats(p)}  trades {len(T)}")
    p, T = run(df, .0005)
    T = pd.DataFrame(T, columns=['d', 'r'])
    srt = T.r.sort_values(ascending=False)
    k = max(1, len(T) // 20)
    out.append(f"  trades 5bp: n {len(T)} win {(T.r > 0).mean():.0%} mean {T.r.mean():+.3%} median {T.r.median():+.3%}; "
               f"long n {(T.d > 0).sum()} sum {T.r[T.d > 0].sum():+.1%}, short n {(T.d < 0).sum()} sum {T.r[T.d < 0].sum():+.1%}; "
               f"top 5% trades {srt.iloc[:k].sum():+.1%} vs rest {srt.iloc[k:].sum():+.1%}")
    y = p.groupby(p.index.year).sum()
    out.append("  by year (sum of 5bp P&L): " + ' '.join(f"{i} {v:+.0%}" for i, v in y.items()))
print('\n'.join(out))
open('engine/reports/btc_big4h.txt', 'w').write('\n'.join(out) + '\n')
