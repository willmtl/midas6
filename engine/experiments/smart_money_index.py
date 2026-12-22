"""Smart Money Index (Lynn Elgert 1990s, popularised by Don Hays; Quantpedia "Smart money index"): emotional money trades
the first 30 minutes, informed money the last hour. SMI = cumulative sum of (last-hour return - first-30-minute return).
SPY / QQQ 5-minute bars 2017-2026 (close_pressure.py loader): first 30 min = open -> 10:00 close, last hour = 15:00 ->
15:55 (known before the market-on-close cutoff). Signal = 20-day change of SMI; divergence = index up over 20 days
while SMI down (bearish). Slope t of the next 5 / 21-day return on the 20-day SMI change [all | <=2021 | 2022+]
(overlapping windows: t scaled by 1/sqrt(h)); books from the close, 1 bp per switch: long when the 20-day SMI change > 0; long except
during bearish divergence; vs buy-and-hold.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/smart_money_index.py"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4


def day_row(tk, d):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    if len(b) < 78:   # full sessions only
        return None
    return dict(d=d, first=b.close.iloc[5] / b.open.iloc[0] - 1, last=b.close.iloc[-2] / b.close.iloc[65] - 1)


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    c = data.bars(tk, '2017-01-01').adj_close
    with ThreadPoolExecutor(8) as ex:
        df = pd.DataFrame([r for r in ex.map(lambda d: day_row(tk, d), c.index) if r]).set_index('d').sort_index()
    smi = (df['last'] - df['first']).reindex(c.index).fillna(0).cumsum()
    ch = smi.diff(20)
    nxt = c.pct_change().shift(-1)
    print(f"\n{tk} {len(df)} full days  [all | <=2021 | 2022+]")
    for h in (5, 21):
        d = pd.DataFrame({'x': ch, 'y': c.shift(-h) / c - 1}).dropna()
        # daily rows of overlapping h-day forward returns: effective n = n / h, so the OLS t is scaled by 1/sqrt(h)
        print(f"  slope t next {h:2d}d on 20d SMI change: " + ' | '.join(f"{tstat(s.x, s.y) / np.sqrt(h):+.1f}" for s in (d, d[:'2021'], d['2022':])))
    print(f"  buy-and-hold                {show(nxt['2017-02':].dropna())}")
    for lab, pos in (('long when SMI 20d change > 0', ch > 0), ('long except bearish divergence', ~((c.pct_change(20) > 0) & (ch < 0)))):
        pos = pos.astype(float)
        print(f"  {lab:32s}{show((pos * nxt - COST * pos.diff().abs())['2017-02':].dropna())}  in {pos['2017-02':].mean():.0%}")
