"""Two outside predictors of the stock market, 2017+ daily bars.
1. Gold-to-platinum ratio (Huang & Kilic 2019, JFE "Gold, platinum, and expected stock returns"): a high log GLD/PPLT
   price ratio signals high economic disaster risk and predicts higher market returns. Signal at each month end:
   log ratio minus its trailing 12-month mean (the paper uses the level; the ETF sample is too short for a level).
   Slope t of next 1m / 3m SPY and QQQ returns [all | <=2021 | 2022+]; book long QQQ next month when the signal > 0.
2. Lunar cycle (Yuan, Zheng & Zhu 2006, JEF "Are investors moonstruck?"): returns are lower in the 15 days around a full
   moon than around a new moon. Phase from the synodic month (29.530589 days from the 2000-01-06 18:14 UTC new moon).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/gold_platinum_lunar.py"""
import numpy as np
import pandas as pd
from engine import data


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z, k):
    return ' | '.join(f"CAGR {((1 + s).prod() ** (k / len(s)) - 1) * 100:+5.1f}% Shp {s.mean() / s.std() * k ** .5:.2f}"
                      for s in (z, z[:'2021'], z['2022':]))


d = pd.DataFrame({tk: data.bars(tk, '2016-12-01').adj_close for tk in ('GLD', 'PPLT', 'SPY', 'QQQ')}).dropna()
m = d.resample('ME').last()
if d.index[-1] < d.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month (data ends mid-month): not a month-end close
    m = m[m.index.to_period('M') < d.index[-1].to_period('M')]
lr = np.log(m.GLD / m.PPLT)
sig = lr - lr.rolling(12).mean()
print("gold/platinum ratio: log GLD/PPLT minus trailing 12m mean  [all | <=2021 | 2022+]")
for tk in ('SPY', 'QQQ'):
    for h in (1, 3):
        x = pd.DataFrame({'x': sig, 'y': m[tk].shift(-h) / m[tk] - 1}).dropna()
        print(f"  {tk} next {h}m slope t " + ' | '.join(f"{tstat(s.x, s.y) / h ** .5:+.1f}" for s in (x, x[:'2021'], x['2022':])) + f" (n {len(x)})")   # overlapping h-month windows: t / sqrt(h) (rough)
    x = pd.DataFrame({'x': sig, 'y': m[tk].pct_change().shift(-1)}).dropna()
    for lab, s in (('buy-and-hold', x.y), ('long when ratio high', x.y.where(x.x > 0, 0)), ('long when ratio low', x.y.where(x.x <= 0, 0))):
        print(f"    {lab:22s} {show(s, 12)}")

r = d[['SPY', 'QQQ']].pct_change().dropna()
ph = ((r.index - pd.Timestamp('2000-01-06 18:14')).total_seconds() / 86400 / 29.530589) % 1   # 0 = new moon, .5 = full
full = pd.Series((ph > .25) & (ph <= .75), r.index)
print("\nlunar: 15 days around full moon vs around new moon, daily mean bp  [all | <=2021 | 2022+]")
for tk in ('SPY', 'QQQ'):
    def one(s):
        a, b = s[full.loc[s.index]], s[~full.loc[s.index]]
        dd = a.mean() - b.mean()
        return f"full {a.mean() * 1e4:+5.1f} new {b.mean() * 1e4:+5.1f} diff t {dd / np.sqrt(a.var() / len(a) + b.var() / len(b)):+.1f}"
    print(f"  {tk} " + ' | '.join(one(s) for s in (r[tk], r[tk][:'2021'], r[tk]['2022':])))
    print(f"    long only new-moon half: {show(r[tk].where(~full, 0), 252)}   hold {show(r[tk], 252)}")
