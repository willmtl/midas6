"""Market liquidity as a sentiment indicator (Baker & Stein 2004, JFM; also Jones 2002 and Statman, Thorley & Vorkink
2006): high aggregate turnover = sentiment-driven trading, followed by low market returns. No shares outstanding here,
so turnover is volume relative to each stock's own history: the cross-section median of log(21-day mean volume /
prior 252-day mean volume) over the top 500 (volume_batch.py universe, loader copied), and SPY's own volume the same
way. Month-end sampling, slope t of the next 1 / 3 / 6-month SPY and QQQ return on the measure [all | <=2021 | 2022+],
and a book: QQQ in cash for the next month when the measure is above its trailing 36-month 80th percentile.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/market_turnover.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP = 500


def members(year):   # same as volume_batch.py
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


cols = {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260:
            continue
        cols.setdefault('v', {}).setdefault(tk, []).append(b.volume * b.close / b.adj_close)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
v = P['v']['2016':]
live = P['live'].reindex(v.index).fillna(False).astype(bool)
rel = lambda x: np.log(x.rolling(21).mean() / x.shift(21).rolling(252).mean())
px = pd.DataFrame({tk: data.bars(tk, '2015-01-01').adj_close for tk in ('SPY', 'QQQ')})
spv = data.bars('SPY', '2015-01-01')
M = pd.DataFrame({'xs_median': rel(v).where(live).median(axis=1),
                  'spy_volume': rel(spv.volume * spv.close / spv.adj_close).reindex(v.index)})['2017':]
me = M.groupby(M.index.to_period('M')).tail(1).dropna()
me = me[me.index.to_period('M') < M.index[-1].to_period('M')]   # data ends mid-December: not a month end
pm = px.reindex(me.index)
print(f"{len(me)} month ends {me.index[0]:%Y-%m}..{me.index[-1]:%Y-%m}; corr of the two measures {me.corr().iloc[0, 1]:+.2f}")
for meas in me:
    x = me[meas]
    print(f"\n{meas}: mean {x.mean():+.2f} sd {x.std():.2f}")
    for tk in ('SPY', 'QQQ'):
        for h in (1, 3, 6):
            d = pd.DataFrame({'x': x, 'y': pm[tk].shift(-h) / pm[tk] - 1}).dropna()
            ts = ' | '.join(f"{tstat(s.x.values, s.y.values) / h ** .5:+.1f}" for s in (d, d[:'2021'], d['2022':]))   # overlapping h-month windows: t / sqrt(h) (rough)
            hiq = d.x > d.x.quantile(.8)
            print(f"  {tk} next {h}m slope t {ts}; top-quintile months {d.y[hiq].mean() * 100:+.2f}% vs rest {d.y[~hiq].mean() * 100:+.2f}%")
    y = pm.QQQ.shift(-1) / pm.QQQ - 1
    out = x > x.rolling(36, min_periods=24).quantile(.8)
    for lab, s in (('QQQ buy-and-hold', y), ('QQQ cash after high turnover', y.where(~out, 0))):
        s = s['2019':].dropna()
        print(f"  {lab:30s} CAGR {((1 + s).prod() ** (12 / len(s)) - 1) * 100:+5.1f}% Shp {s.mean() / s.std() * 12 ** .5:.2f}"
              f" | 2022+ Shp {s['2022':].mean() / s['2022':].std() * 12 ** .5:.2f}  out {out['2019':].mean():.0%}")
