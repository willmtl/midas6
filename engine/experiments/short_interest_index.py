"""Short interest index (Rapach, Ringgenberg & Zhou 2016, JFE): aggregate short interest is the strongest known predictor
of the market return, high short interest = low next-month return. FINRA short interest, about 2,400 stocks per
settlement date (twice a month, 2017-12..2026-11, the cached Polygon dump copied to engine/.cache). No shares
outstanding here, so the measures are volume-scaled: median days-to-cover, and aggregate short interest / aggregate
average daily volume (both in logs). Detrended against the trailing 24 settlements (z-score, no look-ahead; the paper
detrends over the full sample). The signal is known 8 trading days after settlement (FINRA publication lag).
Slope t of the next-period SPY / QQQ return on the z-score [all | <=2021 | 2022+], and a book: long when z < 0
(low short interest), else cash, vs buy-and-hold, per period.
  cp /app/.data/short_interest_polygon.jsonl engine/.cache/   (project folder copy, the exec container has no .data)
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/short_interest_index.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return

LAG = 8


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


si = pd.read_json('engine/.cache/short_interest_polygon.jsonl', lines=True)
si = si[(si.avg_daily_volume > 0) & (si.short_interest > 0)]
g = si.groupby('settlement_date')
m = pd.DataFrame({'dtc_median': np.log(g.days_to_cover.median()),
                  'si_over_adv': np.log(g.short_interest.sum() / g.avg_daily_volume.sum()), 'n': g.size()})
m = m[m.n > 1000]
m.index = pd.to_datetime(m.index)
px = pd.DataFrame({tk: total_return(tk, "2017-06-01")[0] for tk in ('SPY', 'QQQ')}).dropna()
idx = px.index
# signal date: LAG trading days after settlement
pos = np.array([idx.searchsorted(d) + LAG for d in m.index])
m = m[pos < len(idx)]   # not yet published by the data end: drop (clipping to the last session ran it early, truncated the prior period)
m['sig'] = idx[pos[pos < len(idx)]]
m = m[~m.sig.duplicated()].set_index('sig')
print(f"{len(m)} settlements {m.index[0]:%Y-%m-%d}..{m.index[-1]:%Y-%m-%d}")
for meas in ('dtc_median', 'si_over_adv'):
    z = (m[meas] - m[meas].rolling(24).mean()) / m[meas].rolling(24).std()
    print(f"\n{meas}: level {np.exp(m[meas].iloc[0]):.2f} -> {np.exp(m[meas].iloc[-1]):.2f}")
    for tk in ('SPY', 'QQQ'):
        p = px[tk].reindex(m.index)
        for h, lab in ((1, 'next half-month'), (2, 'next month'), (6, 'next 3 months')):
            y = p.shift(-h) / p - 1
            d = pd.DataFrame({"x": z, "y": y}).dropna().iloc[::h]   # non-overlapping h-period returns, else t is inflated
            ts = ' | '.join(f"{tstat(s.x, s.y):+.1f}" for s in (d, d[:'2021'], d['2022':]))
            print(f"  {tk} {lab:16s} slope t {ts}  (n {len(d)}); high-SI mean {d.y[d.x > 0].mean() * 100:+.2f}% low-SI {d.y[d.x <= 0].mean() * 100:+.2f}%")
        y = (p.shift(-1) / p - 1)
        d = pd.DataFrame({'x': z, 'y': y}).dropna()
        bk, bh = d.y.where(d.x <= 0, 0), d.y
        k = 24
        for lab, s in (('buy-and-hold', bh), ('long low-SI', bk)):
            print(f"    {lab:13s} CAGR {((1 + s).prod() ** (k / len(s)) - 1) * 100:+5.1f}% Shp {s.mean() / s.std() * k ** .5:.2f}"
                  f" | 2022+ Shp {s['2022':].mean() / s['2022':].std() * k ** .5:.2f}  in {(d.x <= 0).mean():.0%}")
