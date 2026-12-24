"""r/wallstreetbets 1f5l4c6: hold only the largest US market-cap stock, switch when a new one takes the top spot.
Market cap = Polygon month-start weighted shares outstanding (v3 reference, as of that date) x daily raw close, among
the mega caps that held or neared #1 since 2017. Switch at the close after the new leader is #1 for `--confirm` sessions;
1 bp a side. Benchmarks: QQQ / SPY buy-hold and an equal-weight basket of the same names (monthly rebalanced).
Polygon daily history starts 2016-12. Columns all | <2021 | 2021+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/top_mcap.py"""
import json, os, urllib.error
import numpy as np
import pandas as pd
from engine import data, metrics

NAMES = ('AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'TSLA', 'AVGO')
COST = 1e-4


def shares(tk, months):
    def build():
        out = {}
        for m in months:
            try:   # 404 before a ticker existed under this symbol (META was FB until 2022-06)
                r = json.loads(data._get(f"https://api.polygon.io/v3/reference/tickers/{tk}?date={m:%Y-%m-%d}"
                                         f"&apiKey={os.environ['POLYGON_API_KEY']}"))['results']
            except urllib.error.HTTPError:
                r = {}
            out[m] = r.get('weighted_shares_outstanding') or r.get('share_class_shares_outstanding')
        return pd.DataFrame({'shares': pd.Series(out, dtype=float)})
    return data._cached(f"shares_month/{tk}", build)['shares']


px = pd.DataFrame({t: data.bars(t, start='2016-12-01')['adj_close'] for t in NAMES})      # Polygon share counts are split-adjusted to today
tr = pd.DataFrame({t: data.bars(t, start='2016-12-01')['adj_close'] for t in NAMES}).pct_change()
months = pd.date_range('2016-12-01', px.index[-1], freq='MS')
sh = pd.DataFrame({t: shares(t, months) for t in NAMES}).reindex(px.index, method='ffill')
for t in NAMES:   # Polygon counts before a later split are pre-split (NVDA 2.5B until 2024): scale them to today's basis
    sp = data.splits(t).sort_values('execution_date', ascending=False)
    last = sh[t].dropna().iloc[-1]
    best = sh[t].copy()
    for d in sh.index:   # candidates: the latest k splits after d (k = 0, 1, ...); keep the one nearest today's count
        f, cands = 1.0, [1.0]
        for _, s in sp[pd.to_datetime(sp.execution_date) > d].iterrows():
            f *= s.split_to / s.split_from; cands.append(f)
        best[d] = sh.at[d, t] * min(cands, key=lambda c: abs(np.log(sh.at[d, t] * c / last)))
    sh[t] = best
print(sh.iloc[[0, len(sh) // 2, -1]].div(1e9).round(2))


def eqm(x, m):   # equity over slice m, based at the prior close so the first session's return counts
    e = (1 + x[x.index[x.index < m.start][-1]:m.stop]).cumprod()
    return e / e.iloc[0]


mcap = (px * sh)
lead = mcap.idxmax(axis=1).where(mcap.notna().sum(axis=1) > 0)
print("leader spells:", [(d.date(), t) for d, t in lead[lead != lead.shift()].items()])

for confirm in (1, 5, 20):
    hold, cur, streak, last = [], None, 0, None
    for d, t in lead.items():
        streak, last = (streak + 1 if t == last else 1), t
        if cur is None or (t != cur and streak >= confirm):
            cur = t
        hold.append(cur)
    hold = pd.Series(hold, index=lead.index)
    pos = hold.shift(1)                                     # decided at the close, earn from the next session
    r = pd.Series([tr.at[d, t] if isinstance(t, str) else 0.0 for d, t in pos.items()], index=pos.index).fillna(0)
    r -= (pos != pos.shift(1)).astype(float) * 2 * COST * pos.notna()
    for part, m in (('all', slice('2017-01-01', None)), ('<2021', slice('2017-01-01', '2020-12-31')), ('2021+', slice('2021-01-01', None))):
        s = metrics.stats(eqm(r, m))
        print(f"top-1 confirm {confirm:2d} {part:6s} CAGR {s['cagr']*100:5.1f}% Shp {s['sharpe']:.2f} DD {s['max_dd']*100:6.1f}% "
              f"switches {(pos[m] != pos[m].shift(1)).sum() - 1}")
ew = tr.mean(axis=1).fillna(0)
for name, x in (('EW megacaps', ew), ('QQQ', data.bars('QQQ', start='2016-12-01')['adj_close'].pct_change()),
                ('SPY', data.bars('SPY', start='2016-12-01')['adj_close'].pct_change())):
    for part, m in (('all', slice('2017-01-01', None)), ('<2021', slice('2017-01-01', '2020-12-31')), ('2021+', slice('2021-01-01', None))):
        s = metrics.stats(eqm(x.fillna(0), m))
        print(f"{name:12s} {part:6s} CAGR {s['cagr']*100:5.1f}% Shp {s['sharpe']:.2f} DD {s['max_dd']*100:6.1f}%")
