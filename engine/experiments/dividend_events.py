"""Dividend cut / raise / initiation drift on large caps. Universe: each year's top 500 US stocks by dollar volume
(stock_factors.members, delisted names included). Polygon dividends carry only ex-dates, so the event is the ex-date
(the change is public by then, typically 2-4 weeks after declaration: this tests the post-announcement drift, not the
reaction). Cut: payment < 0.75 x median of the previous 4 while those 4 were steady (max/min < 1.3); raise: > 1.25x;
initiation: first payment on record with >= 2 years of bars before it. Events within 400 days after a split are
dropped (cash amounts are not split-adjusted). Abnormal total return vs SPY from the ex-date close, +20 / +60 / +120
sessions. IS <= 2021 | OOS 2022+ (same split as stock_factors)."""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices
from engine.experiments.income_etfs import total_return

src = open('engine/experiments/stock_factors.py').read()
TOP = 500
exec(src[src.index('def members'):src.index('cols = {}')])
spy = total_return('SPY', '2016-01-01')[0]   # total return on both sides: price-only would charge raisers (higher payouts) their ex-day drops
H = (20, 60, 120)
rows = []
for y in range(2017, 2027):
    for tk in members(y):
        try:
            dv, b = data.dividends(tk), prices(tk, 2014)
            sp = pd.to_datetime(data.splits(tk).execution_date) if len(data.splits(tk)) else pd.DatetimeIndex([])
        except Exception:
            continue
        if b.empty or dv.empty:
            continue
        dv = dv.assign(d=pd.to_datetime(dv.ex_dividend_date)).sort_values('d').drop_duplicates('d')
        c = total_return(tk, '2014-01-01')[0]   # same bars as prices(tk, 2014), dividends reinvested
        for i, (d, amt) in enumerate(zip(dv.d, dv.cash_amount)):
            if d.year != y or ((sp <= d) & (sp > d - pd.Timedelta(days=400))).any():
                continue
            prev = dv.cash_amount.iloc[max(i - 4, 0):i]
            if i == 0:
                kind = 'initiation' if c.index[0] <= d - pd.Timedelta(days=730) else None
            elif len(prev) == 4 and prev.max() / prev.min() < 1.3:
                m = prev.median()
                kind = 'cut' if amt < 0.75 * m else 'raise' if amt > 1.25 * m else None
            else:
                kind = None
            j = c.index.searchsorted(d)
            if kind is None or j >= len(c) or (c.index[j] - d).days > 5:
                continue
            r = {'tk': tk, 'd': c.index[j], 'kind': kind}
            for h in H:
                k = j + h if j + h < len(c) else len(c) - 1 if c.index[-1] < spy.index[-1] - pd.Timedelta(days=10) else None
                if k is not None:   # delisted before +h: last close (cash after), not dropped as NaN
                    d1 = c.index[k]
                    r[h] = c.iloc[k] / c.iloc[j] - 1 - (spy.asof(d1) / spy.asof(c.index[j]) - 1)
            rows.append(r)
df = pd.DataFrame(rows).drop_duplicates(['tk', 'd'])
_tmp = str('engine/.cache/dividend_events.parquet') + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, 'engine/.cache/dividend_events.parquet')
st = lambda r: (lambda r: f"{len(r):4d} {r.mean() * 100:+6.2f}% med {r.median() * 100:+6.2f}% t {r.mean() / r.std() * np.sqrt(len(r)):+5.1f}")(r.dropna().clip(-1, 3))
print("abnormal return vs SPY from the ex-date close: n mean median t | IS <=2021 | OOS 2022+")
for kind, x in df.groupby('kind'):
    for h in H:
        print(f"  {kind:10s} +{h:3d}  {st(x[h])} | {st(x[h][x.d.dt.year <= 2021])} | {st(x[h][x.d.dt.year >= 2022])}", flush=True)
