"""Market-wide illiquidity and turnover as SPY / QQQ timing (Amihud 2002 "Illiquidity and stock returns: cross-section
and time-series effects"; aggregate volume / turnover predicting returns, e.g. Chordia, Roll & Subrahmanyam 2001).
Polygon grouped daily 2016-06..2026, common-looking tickers with close >= $5. Each day, the 500 names with the largest
prior-day dollar volume: ILLIQ = median |return| / dollar volume ($M); DV = their total dollar volume.
Monthly (Amihud's design): level = log mean daily ILLIQ in the month, innovation = level minus the mean of the prior
12 months; same for DV. Next-month SPY / QQQ return by tercile (terciles cut on <= 2021 months) and OLS slope t.
Amihud: expected illiquidity -> higher future returns; an illiquidity shock -> lower same-month, higher next.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/amihud_market.py"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data


def breadth_day(d):   # as volume_batch.py (importing it runs that whole script)
    g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{d:%Y-%m-%d}", adjusted="true")
    return d, pd.DataFrame([r for r in g if r['T'].isalpha() and r.get('c', 0) >= 5])


def build():
    days = data.bars('SPY', start='2016-06-01').index
    prev, rows = None, []
    with ThreadPoolExecutor(8) as ex:
        for d, g in ex.map(breadth_day, days):
            if g.empty:
                continue
            g = g.set_index('T')
            g['dv'] = g.c * g.v / 1e6
            if prev is not None:
                top = prev.dv.nlargest(500).index.intersection(g.index)
                r = (g.c / prev.c).reindex(top) - 1
                rows.append(dict(d=d, illiq=(r.abs() / g.dv.reindex(top)).median(), dv=g.dv.reindex(top).sum()))
            prev = g
    return pd.DataFrame(rows)


def tstat(x, y):   # OLS slope t of y on x
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


D = data._cached('market_illiq_202612', build).set_index('d')
D.index = pd.DatetimeIndex(D.index)
m = np.log(D.resample('ME').mean())
X = {'ILLIQ level': m.illiq, 'ILLIQ innovation': m.illiq - m.illiq.rolling(12).mean().shift(),
     'DV level': m.dv, 'DV innovation': m.dv - m.dv.rolling(12).mean().shift()}
print(f"days {len(D)}, months {len(m)}")
for tk in ('SPY', 'QQQ'):
    c = data.bars(tk, '2016-06-01').adj_close
    last, c = c.index[-1], c.resample('ME').last()
    if last < last + pd.offsets.BMonthEnd(0):   # data ends mid-month: no partial last month as a full one
        c = c.iloc[:-1]
    nxt, same = c.pct_change().shift(-1), c.pct_change()
    print(f"{tk}: next-month return % by tercile [low / mid / high] (n), slope t; same-month return by tercile")
    for k, x in X.items():
        z = pd.DataFrame({'x': x, 'n': nxt, 's': same}).dropna()
        q = z.x[:'2021'].quantile([1 / 3, 2 / 3]).values
        grp = np.digitize(z.x, q)
        fmt = lambda y: ' / '.join(f"{y[grp == g].mean() * 100:+.2f}" for g in range(3))
        print(f"  {k:17s} next {fmt(z.n)} (n {len(z)}) t {tstat(z.x, z.n):+.1f} | <=2021 t {tstat(z.x[:'2021'], z.n[:'2021']):+.1f}"
              f" 2022+ t {tstat(z.x['2022':], z.n['2022':]):+.1f}"
              f" | same {fmt(z.s)} t {tstat(z.x, z.s):+.1f}")
