"""Intraday return periodicity (Heston, Korajczyk & Sadka 2010, JF; Bogousslavsky 2016): a half-hour interval's return
predicts the same half-hour on later days (lags 1, 2, ..., 40 days), from recurring institutional order flow.
SPY / QQQ 5-minute bars 2017-2026 (data.bars_5m), 13 half-hour slots 09:30..16:00 (full sessions only).
- Slope t of slot return on the same slot's return k days ago (pooled, k = 1, 5, 10, 20) and on the mean of the last
  20 / 60 days, [all | <=2021 | 2022+].
- Volume twist: the same, only when the lagged slot traded above its own 20-day slot-volume mean.
- Book: each slot long/short by the sign of its trailing 60-day mean, 1 bp per round trip per slot traded; per-slot means.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/intraday_periodicity.py"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4


def day(tk, d):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    if len(b) != 78:
        return None
    o, c, v = b.open.values.reshape(13, 6), b.close.values.reshape(13, 6), b.volume.values.reshape(13, 6)
    return d, c[:, -1] / o[:, 0] - 1, v.sum(1)


def tt(x, y):
    m = ~(np.isnan(x) | np.isnan(y))
    x, y = x[m], y[m]
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return f"{b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum()):+5.1f}"


for tk in ('SPY', 'QQQ'):
    with ThreadPoolExecutor(8) as ex:
        rows = [r for r in ex.map(lambda d: day(tk, d), data.bars(tk, '2017-01-01').index) if r]
    idx = pd.DatetimeIndex([r[0] for r in rows])
    R = pd.DataFrame([r[1] for r in rows], idx)   # day x slot
    V = pd.DataFrame([r[2] for r in rows], idx)
    hv = V > V.rolling(20).mean().shift()
    per = lambda s: (s, s[:'2021'], s['2022':]) if isinstance(s, pd.Series) else (s, s[s.year <= 2021], s[s.year >= 2022])
    print(f"\n{tk} {len(R)} full days; slot mean bp: " + ' '.join(f"{x * 1e4:+.1f}" for x in R.mean()))
    for k in (1, 5, 10, 20):
        L = R.shift(k)
        print(f"  lag {k:2d} slope t " + ' | '.join(tt(L.loc[i].values.ravel(), R.loc[i].values.ravel()) for i in per(R.index))
              + "   high-volume lag only " + ' | '.join(tt(L.where(hv.shift(k)).loc[i].values.ravel(), R.loc[i].values.ravel()) for i in per(R.index)))
    for n in (20, 60):
        M = R.rolling(n).mean().shift()
        print(f"  mean of last {n} days slope t " + ' | '.join(tt(M.loc[i].values.ravel(), R.loc[i].values.ravel()) for i in per(R.index)))
    pos = np.sign(R.rolling(60).mean().shift())
    pnl = pos * R - COST * pos.abs()
    d = pnl.sum(1)['2017-04':]
    print("  book all slots, daily: " + ' | '.join(f"{s.mean() * 1e4:+.1f}bp Shp {s.mean() / s.std() * 252 ** .5:+.2f}" for s in per(d)))
    print("  per slot mean bp net: " + ' '.join(f"{x * 1e4:+.1f}" for x in pnl['2017-04':].mean()))
    g = (pos * R)['2017-04':].sum(1)
    print(f"  gross {g.mean() * 1e4:+.2f}bp/day, cost {COST * pos.abs().sum(1).mean() * 1e4:.1f}bp/day")
