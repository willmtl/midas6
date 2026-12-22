"""Dash for cash (Etula, Rinne, Suominen & Vaittinen 2020, RFS): month-end payment needs make investors sell equities
in the days before the turn of the month. US returns are low on trading days -7..-4 before the last trading day (0) and
high on -3..+3. SPY / QQQ daily 2017-2026 (data.bars). Mean return per window and per relative day, t, [all | <=2021 | 2022+],
and an avoid-the-dash book (cash on days -7..-4) vs buy-and-hold.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/dash_for_cash.py"""
import numpy as np
import pandas as pd
from engine import data

for tk in ('SPY', 'QQQ'):
    c = data.bars(tk, '2016-11-01').adj_close
    r = c.pct_change()['2017':]
    if c.index[-1] < c.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month: its last day is not the turn of the month
        r = r[r.index < c.index[-1].to_period('M').start_time]
    m = r.index.to_period('M')
    pos = r.groupby(m).cumcount()
    rel = pos - r.groupby(m).transform('size') + 1   # 0 = last trading day of the month, -1 the day before ...
    rel = rel.where(rel >= -12, pos + 1)             # first days of the month: +1, +2, ...
    print(f"\n{tk}  mean bp, t  [all | <=2021 | 2022+]")

    def one(x):
        return ' | '.join(f"{s.mean() * 1e4:+5.1f} t {s.mean() / s.std() * len(s) ** .5:+4.1f}" for s in (x, x[:'2021'], x['2022':]))
    print(f"  {'all days':16s} {one(r)}")
    for lab, w in (('dash -7..-4', rel.between(-7, -4)), ('turn -3..+3', rel.between(-3, 0) | rel.between(1, 3)), ('rest', ~(rel.between(-7, 0) | rel.between(1, 3)))):
        print(f"  {lab:16s} {one(r[w])}")
    for d in list(range(-10, 1)) + [1, 2, 3]:
        print(f"    day {d:+3d}       {one(r[rel == d])}")
    for lab, x in (('buy-and-hold', r), ('cash on -7..-4', r.where(~rel.between(-7, -4), 0) - 1e-4 * rel.between(-7, -4).astype(int).diff().abs().fillna(0))):
        print(f"  {lab:16s} " + ' | '.join(f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+5.1f}% Shp {s.mean() / s.std() * 252 ** .5:.2f}" for s in (x, x[:'2021'], x['2022':])))
