"""Treasury quarterly refunding announcements (QRA). Since the Nov 2023 refunding (smaller coupon sizes, stocks +1.6% that day)
practitioners and papers on "activist Treasury issuance" (Miran & Roubini 2024, Hudson Bay) read QRA days as a rates/equity
event. Refunding statement = the Wednesday falling 29th of Jan/Apr/Jul/Oct through the 4th of the next month (QRA schedule; a
few years moved by a day, ignored). QQQ return on the QRA day, the day before and the 3 sessions after vs all other days, 2017+.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/qra_event.py"""
import pandas as pd
from engine import data

q = data.bars('QQQ', '2016-12-01').adj_close.pct_change().dropna()
d = pd.date_range('2017-01-01', '2026-12-31')
wed = d[(d.weekday == 2) & (((d.month.isin([1, 4, 7, 10])) & (d.day >= 29)) | ((d.month.isin([2, 5, 8, 11])) & (d.day <= 4)))]
pos = q.index.get_indexer(wed, method='bfill')
pos = pos[pos >= 0]
for lab, offs in (('day before', [-1]), ('QRA day', [0]), ('3 sessions after', [1, 2, 3])):
    m = pd.Series(False, q.index)
    for o in offs:
        m.iloc[[p + o for p in pos if 0 <= p + o < len(q)]] = True
    for a, s in (('<=2022', slice(None, '2022')), ('2023+', slice('2023', None)), ('all', slice(None))):
        mm, z = m[s], q[s]
        print(f"{lab:18s} {a:7s} n {mm.sum():3d}: {z[mm].mean() * 1e4:+6.1f} bp vs {z[~mm].mean() * 1e4:+5.1f} (t {(z[mm].mean() - z[~mm].mean()) / (z[mm].var() / mm.sum() + z[~mm].var() / (~mm).sum()) ** .5:+.1f}), hit {(z[mm] > 0).mean():.0%}")
