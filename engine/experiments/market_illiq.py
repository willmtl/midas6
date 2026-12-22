"""Market illiquidity timing (Amihud 2002, JFM "Illiquidity and stock returns: cross-section and time-series effects"):
expected market illiquidity raises the expected return, an illiquidity shock lowers the same-month return. Market ILLIQ
= each month's cross-section median of the stock's mean daily |r| / dollar volume, top 500 by dollar volume (pairs_ggr.py
universe), dollar volume taken as a share of that day's universe total so the series has no growth trend. Plus SPY's
own monthly Amihud (|r| / dollar volume, deflated by its trailing 252-day mean dollar volume).
Shock = log ILLIQ minus its trailing 12-month mean. Slope t of next-month and next-3-month SPY / QQQ returns on the
shock [all | <=2021 | 2022+], and a book: long QQQ next month when the shock > 0 (high expected premium), else cash.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/market_illiq.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices


def members(year):   # same as volume_batch.py
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:500]]


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


R, DV = {}, {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y)
        except Exception:
            continue
        b = b[b.index.year == y]
        R.setdefault(tk, []).append(b.adj_close.pct_change().abs())
        DV.setdefault(tk, []).append(b.close * b.volume)
R, DV = ({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()} for d in (R, DV))
R, DV = pd.DataFrame(R).sort_index(), pd.DataFrame(DV).sort_index()
DV = DV.where(DV > 0)
ill = (R * DV.sum(1).values[:, None] / DV).resample('ME').mean().median(1)
spy = data.bars('SPY', '2015-01-01')
sdv = spy.close * spy.volume
sill = (spy.adj_close.pct_change().abs() / (sdv / sdv.rolling(252).mean())).resample('ME').mean()
px = pd.DataFrame({tk: data.bars(tk, '2015-01-01').adj_close for tk in ('SPY', 'QQQ')}).resample('ME').last()
if spy.index[-1] < spy.index[-1] + pd.offsets.BMonthEnd(0):   # data ends mid-month: no partial last month as a full one
    px = px.iloc[:-1]
print(f"market ILLIQ months {ill.index[0]:%Y-%m}..{ill.index[-1]:%Y-%m}")
for lab, m in (('market ILLIQ', ill), ('SPY Amihud', sill['2016':])):
    lm = np.log(m)
    shock = lm - lm.rolling(12).mean().shift()
    print(f"\n{lab}: corr of shock with same-month SPY return {shock.corr(px.SPY.pct_change().reindex(shock.index)):+.2f}")
    for tk in ('SPY', 'QQQ'):
        for h in (1, 3):
            d = pd.DataFrame({'x': shock, 'y': px[tk].shift(-h) / px[tk] - 1}).dropna()
            ts = ' | '.join(f"{tstat(s.x, s.y) / h ** .5:+.1f}" for s in (d, d[:'2021'], d['2022':]))   # overlapping h-month windows: t / sqrt(h) (rough)
            print(f"  {tk} next {h}m slope t {ts} (n {len(d)})")
        d = pd.DataFrame({'x': shock, 'y': px[tk].pct_change().shift(-1)}).dropna()
        for bl, s in (('buy-and-hold', d.y), ('long after shock > 0', d.y.where(d.x > 0, 0)), ('long after shock <= 0', d.y.where(d.x <= 0, 0))):
            print(f"    {bl:22s} " + ' | '.join(f"CAGR {((1 + z).prod() ** (12 / len(z)) - 1) * 100:+5.1f}% Shp {z.mean() / z.std() * 12 ** .5:.2f}"
                                               for z in (s, s[:'2021'], s['2022':])))
