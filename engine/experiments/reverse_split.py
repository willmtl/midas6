"""Reverse-split drift. All US reverse splits since 2017 from Polygon's market-wide splits feed (ETFs dropped via the
reference tickers list, active and delisted). Event = execution date (the split is announced 1-3 weeks earlier, so this
tests the post-split drift, the short side of the literature). Abnormal return vs IWM on adj_close from the execution
close, +5 / +20 / +60 / +120 / +250 sessions, split by ratio (>= 1:10 or not) and pre-split price (< $1 or not).
IS <= 2021 | OOS 2022+. A short book pays borrow on these names (often hard to borrow, 20-100%+ a year): read the
mean as the gross ceiling."""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

sp = data._cached('splits_all', lambda: pd.DataFrame(data._polygon('/v3/reference/splits', limit=1000, **{'execution_date.gte': '2017-01-01'})))
etf = data._cached('etfs_all', lambda: pd.DataFrame(
    data._polygon('/v3/reference/tickers', type='ETF', market='stocks', active='true', limit=1000)
    + data._polygon('/v3/reference/tickers', type='ETF', market='stocks', active='false', limit=1000)))
rs = sp[(sp.split_to < sp.split_from) & ~sp.ticker.isin(etf.ticker) & ~sp.ticker.str.contains(r'[^A-Z]')]
rs = rs.assign(d=pd.to_datetime(rs.execution_date), ratio=rs.split_from / rs.split_to)
rs = rs[rs.d <= '2026-11-30'].drop_duplicates(['ticker', 'd'])
print(f"{len(rs)} reverse splits 2017+ on {rs.ticker.nunique()} tickers", flush=True)
iwm = data.bars('IWM', '2016-01-01')['adj_close']
H = (5, 20, 60, 120, 250)
rows = []
for tk, x in rs.groupby('ticker'):
    try:
        c = prices(tk, 2016)['adj_close']
    except Exception:
        continue
    if c.empty:
        continue
    raw = data.bars(tk, '2016-01-01')['close']
    for d, ratio in zip(x.d, x.ratio):
        j = c.index.searchsorted(d)
        if j < 1 or j >= len(c) or (c.index[j] - d).days > 5:
            continue
        r = {'tk': tk, 'd': c.index[j], 'ratio': ratio, 'pre': raw.iloc[j - 1]}
        dead = c.index[-1] < iwm.index[-1] - pd.Timedelta(days=10)   # delisted: held to the last close, not dropped
        for h in H:
            if j + h < len(c) or dead:
                k = min(j + h, len(c) - 1)
                r[h] = c.iloc[k] / c.iloc[j] - iwm.asof(c.index[k]) / iwm.asof(c.index[j])
        rows.append(r)
df = pd.DataFrame(rows)
_tmp = str('engine/.cache/reverse_split.parquet') + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, 'engine/.cache/reverse_split.parquet')
st = lambda r: (lambda r: f"{len(r):4d} {r.mean() * 100:+7.2f}% med {r.median() * 100:+7.2f}% t {r.mean() / r.std() * np.sqrt(len(r)):+5.1f}")(r.dropna().clip(-1, 3))
print("abnormal return vs IWM from the execution close: n mean median t | IS <=2021 | OOS 2022+")
for name, g in [('all', df), ('ratio >= 10', df[df.ratio >= 10]), ('ratio < 10', df[df.ratio < 10]),
                ('pre < $1', df[df.pre < 1]), ('pre >= $1', df[df.pre >= 1])]:
    for h in H:
        print(f"  {name:12s} +{h:3d}  {st(g[h])} | {st(g[h][g.d.dt.year <= 2021])} | {st(g[h][g.d.dt.year >= 2022])}", flush=True)
