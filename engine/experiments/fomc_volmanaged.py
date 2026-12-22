"""Two timing papers on SPY / QQQ daily bars 2017-2026 (data.bars), each a book vs buy-and-hold, 1 bp per unit traded.
- FOMC cycle (Cieslak, Morse & Vissing-Jorgensen 2019, JF): the equity premium is earned in even weeks of the FOMC
  cycle, trading days -1..3, 9..13, 19..23, 29..33 around each scheduled meeting. Book: long in even weeks, else cash.
- Volatility-managed exposure (Moreira & Muir 2017, JF): weight = c / last month's realised variance, c set so the
  expanding-mean weight is 1 (no look-ahead), cap 2. Volume twist: the same with last month's volume relative to its
  1-year mean in place of the variance (high volume = high risk), and the product of both.
CAGR / Sharpe / DD [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/fomc_volmanaged.py"""
import re
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data

FOMC = """2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13
2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19
2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11""".split() + \
    re.search(r'FOMC = """(.*?)"""', (Path(__file__).parent / 'event_straddles.py').read_text(), re.S).group(1).split()
COST = 1e-4


def show(x):
    def one(s):
        return (f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f} "
                f"DD {((1 + s).cumprod() / (1 + s).cumprod().cummax().clip(lower=1) - 1).min() * 100:6.1f}%")
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    b = data.bars(tk, '2016-01-01')
    r = b.adj_close.pct_change()
    v = b.volume * b.close / b.adj_close   # split-adjusted share volume
    i = np.arange(len(r))
    pos = r.index.searchsorted(pd.to_datetime(FOMC))
    k = pd.Series(np.nan, r.index)   # trading days since the last scheduled meeting (day 0 = meeting day)
    for p in pos:
        if p < len(r):
            k.iloc[max(p - 1, 0):] = i[max(p - 1, 0):] - p
    even = k.isin([-1, 0, 1, 2, 3, 9, 10, 11, 12, 13, 19, 20, 21, 22, 23, 29, 30, 31, 32, 33])
    rv = (r ** 2).rolling(21).mean().shift()
    vr = (v.rolling(21).mean() / v.rolling(252).mean()).shift()
    r, even, rv, vr = r['2017':], even['2017':], rv['2017':], vr['2017':]
    print(f"\n{tk} {r.index[0]:%Y-%m-%d}..{r.index[-1]:%Y-%m-%d}   [all | <=2021 | 2022+]")
    print(f"  buy-and-hold            {show(r)}")
    w = even.astype(float)   # meeting calendar known in advance: even[t] marks day t's return
    print(f"  FOMC even weeks ({w.mean():.0%} in) {show(w * r - w.diff().abs().fillna(0) * COST)}")
    print(f"  FOMC odd weeks          {show((1 - w) * r)}")
    for lab, risk in (('vol-managed 1/var', rv), ('volume-managed 1/relvol', vr), ('vol x volume', rv * vr)):
        raw = 1 / risk
        w = (raw / raw.expanding(63).mean()).clip(upper=2).fillna(1)
        print(f"  {lab:23s} {show(w * r - w.diff().abs().fillna(0) * COST)}  mean w {w.mean():.2f}")
        wm = w / w.mean()   # same average exposure as buy-and-hold (uses the full-sample mean, only for the Sharpe check)
        print(f"  {lab + ' (mean 1)':23s} {show(wm * r - wm.diff().abs().fillna(0) * COST)}")
