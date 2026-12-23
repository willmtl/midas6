"""ICT / SMC setups and the ORB + 9 EMA pullback popular on X (late 2026), standalone, on SPY / QQQ / GLD regular-session
5-minute bars 2017+ (data.bars_5m, Polygon). One trade per setup per day (the first signal), entry at the next bar's
open (or a resting limit at the level, filled at the open if the bar gaps through), stop and target checked on 5-min
highs / lows (stop first when both touch a bar), else out at the 15:55 bar close. 1 bp a side.
  sweep   liquidity sweep: after 09:45 a bar trades above the prior-day high and closes back below it -> short (mirror
          at the prior-day low); stop = day's extreme, target 2R
  choch   sweep, then a close beyond the sweep bar's opposite end (change of character) -> enter; stop the extreme, 2R
  fvg     first fair value gap after 10:00 (low[i] > high[i-2] bullish, mirror bearish); limit at the gap edge on the
          retrace, stop beyond bar i-2, target 2R
  sb      silver bullet: fvg with gap and entry inside 10:00-11:00
  ob      order block: break of structure = first close beyond the 09:30-10:00 range; last opposite candle before the
          break = block; limit at its near edge on the retest, stop beyond its far end, 2R
  ote     same break; impulse from the session extreme before it to the best price since; limit at the 70.5% retrace
          (middle of 62-79%), stop beyond the impulse start, target the impulse end
  ema9    15-min opening range breakout (close beyond), then the first bar touching the 5-min EMA9 and closing on the
          trend side -> enter next open, stop the other side of the range, hold to the close
Each also with ICT daily bias (trade only in the direction of prior close vs its 20-day SMA): suffix "+b".
Mean bp per trade, t, hit, Sharpe of the daily book (1x notional per trade) [all | <=2023 | 2024+].
  deck-stack exec backend -- python -u -m engine.experiments.ict_smc"""
from concurrent.futures import ThreadPoolExecutor
import os
import numpy as np
import pandas as pd
from engine import data

COST = float(os.environ.get('COST', 1e-4))


def sim(b, i, side, stop, tgt, px=None):
    """Enter at bar i (at px if given: a resting limit, else the open); returns net return."""
    o, h, l, c = (b[k].to_numpy() for k in ('open', 'high', 'low', 'close'))
    e = o[i] if px is None else (min(px, o[i]) if side > 0 else max(px, o[i]))
    x = c[-1]
    for j in range(i, len(o)):
        if (l[j] <= stop) if side > 0 else (h[j] >= stop):
            x = (min(stop, o[j]) if side > 0 else max(stop, o[j])) if j > i or px is None else stop
            break
        if tgt is not None and ((h[j] >= tgt) if side > 0 else (l[j] <= tgt)):
            x = tgt if j > i or px is not None else tgt
            break
    return side * (x / e - 1) - 2 * COST


def first_touch(b, start, side, level, end=None):
    """First bar >= start whose range reaches a limit at level (buy limit for side>0)."""
    l, h = b.low.to_numpy(), b.high.to_numpy()
    for j in range(start, len(b) - 1 if end is None else end):
        if (l[j] <= level) if side > 0 else (h[j] >= level):
            return j
    return None


def setups(b, pdh, pdl):
    o, h, l, c = (b[k].to_numpy() for k in ('open', 'high', 'low', 'close'))
    t = list(b.index.strftime('%H:%M'))
    n, out = len(b), {}
    # sweep / choch: first sweep of PDH or PDL after 09:45
    for i in range(3, n - 2):
        side = -1 if (h[i] > pdh and c[i] < pdh) else 1 if (l[i] < pdl and c[i] > pdl) else 0
        if side:
            ext = h[:i + 1].max() if side < 0 else l[:i + 1].min()
            stop = ext + (ext - o[i + 1]) * 0 if True else None
            r = abs(o[i + 1] - ext)
            if r > 0:
                out['sweep'] = (side, sim(b, i + 1, side, ext, o[i + 1] - side * 2 * r * -1 if False else o[i + 1] + side * 2 * r))
            lvl = l[i] if side < 0 else h[i]
            for j in range(i + 1, n - 2):
                if (h[j] > ext) if side < 0 else (l[j] < ext):
                    break
                if (c[j] < lvl) if side < 0 else (c[j] > lvl):
                    r = abs(o[j + 1] - ext)
                    if r > 0:
                        out['choch'] = (side, sim(b, j + 1, side, ext, o[j + 1] + side * 2 * r))
                    break
            break
    # fvg / silver bullet
    for name, lo, hi in (('fvg', '10:00', '15:30'), ('sb', '10:00', '11:00')):
        for i in range(2, n - 2):
            if not lo <= t[i] < hi:
                continue
            side = 1 if l[i] > h[i - 2] else -1 if h[i] < l[i - 2] else 0
            if not side:
                continue
            px, stop = (l[i], l[i - 2]) if side > 0 else (h[i], h[i - 2])
            end = next((k for k in range(i + 1, n) if t[k] >= hi), n - 1) if name == 'sb' else None
            j = first_touch(b, i + 1, side, px, end)
            if j is not None and abs(px - stop) > 0:
                out[name] = (side, sim(b, j, side, stop, px + side * 2 * abs(px - stop), px))
            break
    # break of the 09:30-10:00 range -> order block, OTE
    k0 = t.index('10:00') if '10:00' in t else None
    if k0:
        orh, orl = h[:k0].max(), l[:k0].min()
        for i in range(k0, n - 2):
            side = 1 if c[i] > orh else -1 if c[i] < orl else 0
            if not side:
                continue
            blk = [k for k in range(i) if ((c[k] < o[k]) if side > 0 else (c[k] > o[k]))]
            if blk:
                k = blk[-1]
                px, stop = (h[k], l[k]) if side > 0 else (l[k], h[k])
                j = first_touch(b, i + 1, side, px)
                if j is not None and abs(px - stop) > 0:
                    out['ob'] = (side, sim(b, j, side, stop, px + side * 2 * abs(px - stop), px))
            start = l[:i + 1].min() if side > 0 else h[:i + 1].max()
            for j in range(i + 1, n - 1):
                end = h[i:j].max() if side > 0 else l[i:j].min()
                px = end - side * .705 * abs(end - start)
                if (l[j] <= px) if side > 0 else (h[j] >= px):
                    out['ote'] = (side, sim(b, j, side, start, end, px))
                    break
                if (l[j] <= start) if side > 0 else (h[j] >= start):
                    break
            break
    # ORB-15 + 9 EMA pullback
    ema = b.close.ewm(span=9, adjust=False).mean().to_numpy()
    if '09:45' in t:
        k0 = t.index('09:45')
        rh, rl = h[:k0].max(), l[:k0].min()
        side = 0
        for i in range(k0, n - 2):
            if not side:
                side = 1 if c[i] > rh else -1 if c[i] < rl else 0
                continue
            if ((l[i] <= ema[i] and c[i] > ema[i]) if side > 0 else (h[i] >= ema[i] and c[i] < ema[i])):
                out['ema9'] = (side, sim(b, i + 1, side, rl if side > 0 else rh, None))
                break
    return out


def day_rows(tk, d, pdh, pdl, bias):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return []
    if b is None or len(b) < 78:
        return []
    return [dict(tk=tk, d=d, s=s, side=side, ret=r, bias=side == bias) for s, (side, r) in setups(b, pdh, pdl).items()]


def line(x, days):
    def one(m):
        y = x[m]
        if len(y) < 20:
            return '  n<20'
        dr = y.groupby('d').ret.mean().reindex(days[m(days)] if callable(m) else days, fill_value=0)
        return (f"n {len(y):5d} {1e4 * y.ret.mean():+6.1f}bp t {y.ret.mean() / y.ret.std() * np.sqrt(len(y)):+5.1f} "
                f"hit {(y.ret > 0).mean():.0%}")
    yr = x.d.dt.year
    return ' | '.join(one(m) for m in (yr > 0, yr <= 2023, yr >= 2024))


def sharpe(x, days):
    r = x.groupby('d').ret.mean().reindex(days, fill_value=0)
    return r.mean() / r.std() * np.sqrt(252)


rows, alldays = [], {}
for tk in ('SPY', 'QQQ', 'GLD'):
    db = data.bars(tk, '2016-11-01')
    pdh, pdl = db.high.shift(), db.low.shift()
    bias = np.sign(db.close - db.close.rolling(20).mean()).shift()
    days = db.index[db.index >= '2017-01-01']
    alldays[tk] = days
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(lambda d: day_rows(tk, d, pdh[d], pdl[d], bias[d]), days):
            rows += r
df = pd.DataFrame(rows)
_tmp = str('engine/.cache/ict_smc.parquet') + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, 'engine/.cache/ict_smc.parquet')
print("ICT/SMC + ORB-9EMA, 5-min RTH, 1 bp a side. [all | <=2023 | 2024+]; Sharpe of daily book all/IS/OOS")
for tk, x in df.groupby('tk'):
    days = alldays[tk]
    print(f"\n{tk}: {x.d.nunique()} days")
    for s in ('sweep', 'choch', 'fvg', 'sb', 'ob', 'ote', 'ema9'):
        for lab, y in ((s, x[x.s == s]), (s + '+b', x[(x.s == s) & x.bias])):
            sh = [sharpe(y[m], days[mm]) for m, mm in ((y.d.dt.year > 0, days.year > 0),
                                                       (y.d.dt.year <= 2023, days.year <= 2023),
                                                       (y.d.dt.year >= 2024, days.year >= 2024))]
            print(f"  {lab:8s} {line(y, days)}  Sh {sh[0]:+.2f}/{sh[1]:+.2f}/{sh[2]:+.2f}")
