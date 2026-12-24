"""Break and retest of the previous day / week / month high and low (video lYaJCZodLjE, NQ 2008-2026: daily level PF < 1 and
loses to a fake line; weekly and monthly levels made money in both periods and beat both controls), 2026-12-23.
Rules as the video: 5m candles (resampled from 1m RTH bars, so levels are RTH highs/lows). Break = a 5m close beyond the level;
retest within 60 candles = a candle reaching within 0.1 ATR of the level (or through) and closing back on the break side, entry
at that close (no entry after 15:30); a close back through the level first cancels the break. ATR = mean 5m range of the prior
14 candles. Stop = level -/+ 1 ATR; target 1R / 2R / 3R; exit at the end of the level's period (day / week / month), gaps fill
at the open. One trade per level per period. 1 bp a side. Control: the video's fake line (the level's distance from the
period's first open borrowed from another period in the same year), 20 shuffles. QQQ / SPY / IWM 2020-2026.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/bnr.py"""
import numpy as np
import pandas as pd
from engine.experiments.vwap_fade import bars1

COST = 1e-4
RS = (1, 2, 3)


def five(tk):
    df = bars1(tk)
    g = df.groupby(df.index.date)
    out = [x.resample('5min').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna() for _, x in g]
    return pd.concat(out)


def levels(b, kind):
    d = pd.Series(b.index.normalize(), b.index)
    key = {'D': d.dt.to_period('D'), 'W': d.dt.to_period('W'), 'M': d.dt.to_period('M')}[kind]
    hi, lo, op = b.high.groupby(key).max(), b.low.groupby(key).min(), b.open.groupby(key).first()
    return key, hi.shift(1), lo.shift(1), op


def scan(b, key, LH, LL):
    """trades list (date, side, R gross for each target, px, stop) on 5m bars b with per-period levels LH / LL"""
    o, h, l, c = (b[k].values for k in ('open', 'high', 'low', 'close'))
    atr = (b.high - b.low).rolling(14).mean().shift(1).values
    late = (b.index.strftime('%H:%M') > '15:30')
    pid = key.values
    kc = pd.factorize(pid)[0]
    end = np.r_[np.flatnonzero(np.diff(kc)), len(kc) - 1]   # last bar index of each period
    endof = end[kc]
    lh, ll = LH.reindex(pid).values, LL.reindex(pid).values
    T = []
    for side, L in ((1, lh), (-1, ll)):
        st, brk = 0, 0   # 0 idle, 1 broken, 2 done
        for k in range(len(c)):
            if k == 0 or kc[k] != kc[k - 1]:
                st = 0
            if st == 2 or np.isnan(L[k]) or np.isnan(atr[k]):
                continue
            lev, a = L[k], atr[k]
            beyond = (c[k] - lev) * side > 0
            if st == 0:
                if beyond:
                    st, brk = 1, k
                continue
            if not beyond:
                st = 0
                continue
            if k - brk > 60:
                st = 2
                continue
            if late[k] or not ((l[k] <= lev + .1 * a) if side > 0 else (h[k] >= lev - .1 * a)):
                continue
            st = 2
            px, stop = c[k], lev - side * a
            risk = abs(px - stop)
            rr = []
            for R in RS:
                tg, ex = px + side * R * risk, c[endof[k]]
                for j in range(k + 1, endof[k] + 1):
                    if (l[j] <= stop) if side > 0 else (h[j] >= stop):
                        ex = min(stop, o[j]) if side > 0 else max(stop, o[j])
                        break
                    if (h[j] >= tg) if side > 0 else (l[j] <= tg):
                        ex = max(tg, o[j]) if side > 0 else min(tg, o[j])
                        break
                rr.append(side * (ex - px) / risk - 2 * COST * px / risk)
            T.append((b.index[k], side, *rr, side * (ex - px) / px))
    return pd.DataFrame(T, columns=['t', 'side', *[f'R{R}' for R in RS], 'g3'])


def fake(key, LH, LL, op, rng):
    """the video's fake line: distance from the period's first open borrowed from another period of the same year"""
    per = op.index
    yr = np.array([p.start_time.year for p in per])
    idx = np.arange(len(per))
    src = idx.copy()
    for y in np.unique(yr):
        m = idx[yr == y]
        src[m] = rng.permutation(m)
    dh = (LH - op).values[src]
    dl = (LL - op).values[src]
    return pd.Series(op.values + dh, per), pd.Series(op.values + dl, per)


def row(T, R):
    x = T[f'R{R}']
    if len(x) < 5:
        return f'n {len(x)}'
    gp, gl = x[x > 0].sum(), -x[x < 0].sum()
    return f"n {len(x):4d} win {(x > 0).mean():4.0%} PF {gp / gl:4.2f} R {x.mean():+.3f} t {x.mean() / x.std() * len(x) ** .5:+5.2f}"


if __name__ == '__main__':
    out = [__doc__.split('\n')[0]]
    rng = np.random.default_rng(0)
    for tk in ('QQQ', 'SPY', 'IWM'):
        b = five(tk)
        for kind in ('D', 'W', 'M'):
            key, LH, LL, op = levels(b, kind)
            T = scan(b, key, LH, LL)
            F = [scan(b, key, *fake(key, LH, LL, op, rng)) for _ in range(20)]
            out.append(f"\n{tk} previous-{ {'D': 'day', 'W': 'week', 'M': 'month'}[kind]} level ({len(T) / 6.9:.0f} trades/yr)")
            for R in RS:
                fk = [f[f'R{R}'].mean() for f in F]
                out.append(f"  {R}R all  {row(T, R)} | fake R median {np.median(fk):+.3f}, real beats {np.mean(T[f'R{R}'].mean() > np.array(fk)):4.0%}")
                for nm, lo, hi in (('20-23', '2020', '2024'), ('24+  ', '2024', '2027')):
                    out.append(f"  {R}R {nm} {row(T[(T.t >= lo) & (T.t < hi)], R)}")
            out.append(f"  3R long {row(T[T.side > 0], 3)} | short {row(T[T.side < 0], 3)}")
            out.append('  3R by year R/trade: ' + ' '.join(f"{y} {v:+.2f}" for y, v in T.R3.groupby(T.t.dt.year).mean().items()))
    open('engine/reports/bnr.txt', 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))
