"""O/S ratio (Johnson & So 2012, JFE): option volume over stock volume reflects informed short-side trading, so a high
O/S predicts lower returns. Here at the index level as a timing signal: QQQ / SPY option volume (all strikes, DTE <= 60,
cached ThetaData chain_eod 2020-2026) x 100 over share volume, as a ratio to its trailing 60-day mean. Next 5 / 20-day
return by quintile and slope t [all | 2020-2022 | 2023+], and a book that holds cash in the top quintile.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/os_ratio.py"""
import numpy as np
import pandas as pd
from engine import data

for tk in ('QQQ', 'SPY'):
    ov = pd.concat([data.chain_eod(tk, y).groupby('date').volume.sum() for y in range(2020, 2027)]).groupby(level=0).sum()
    b = data.bars(tk, '2019-06-01')
    z = (ov * 100 / b.volume.reindex(ov.index)).dropna()
    z = z / z.rolling(60).mean().shift()
    z = z.shift()   # the day's option volume is final only after the 16:00 close: usable from the next close
    c = b.adj_close
    print(f"\n{tk} {z.dropna().index[0]:%Y-%m-%d}..{z.index[-1]:%Y-%m-%d}  O/S median {(ov * 100 / b.volume).median():.2f}")
    for h in (5, 20):
        y = (c.shift(-h) / c - 1).reindex(z.index)
        df = pd.DataFrame({'z': z, 'y': y}).dropna()
        q = pd.qcut(df.z.rank(pct=True), 5, labels=False)
        t = []
        for s in (df, df[:'2022'], df['2023':]):
            bb = np.polyfit(s.z, s.y, 1); e = s.y - np.polyval(bb, s.z)
            t.append(bb[0] / np.sqrt((e ** 2).sum() / (len(s) - 2) / ((s.z - s.z.mean()) ** 2).sum()) / np.sqrt(h))   # overlap-adjusted (rough)
        print(f"  {h:2d}d  slope t/sqrt(h) {' | '.join(f'{x:+.1f}' for x in t)}   quintile means % " +
              ' '.join(f"{df.y[q == i].mean() * 100:+.2f}" for i in range(5)))
    r = c.pct_change().shift(-1).reindex(z.index).dropna()
    top = (z.dropna().expanding(60).rank(pct=True) > .8).reindex(r.index, fill_value=False)   # top quintile vs history up to each day (no look-ahead)
    for lab, x in (('buy-and-hold', r), ('cash in top O/S quintile', r.where(~top, 0))):
        print(f"  {lab:26s} " + ' | '.join(f"Shp {s.mean() / s.std() * 252 ** .5:.2f}" for s in (x, x[:'2022'], x['2023':])))
