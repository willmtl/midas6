"""r/stocks / r/investing / r/algotrading stock-picking factors, cross-sectional and point-in-time: each January the top 500
US stocks by dollar volume on the first session (Polygon grouped daily, delisted names included), held that year only.
Factors on daily adjusted closes: momentum 12-1 / 6-1 / 3-1, 1-month and 1-week reversal, 52-week-high proximity,
distance above SMA200, 60-day volatility (low and high), max daily return (lottery), RSI(14), IBS, 20-day volume surge.
Long the top or bottom decile / quintile, equal weight, rebalanced weekly or monthly, 10 bp a side on turnover; also
decile spread (long minus short). Score = Sharpe of excess over the equal-weight universe. Columns IS 2017-2021 | OOS 2022+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/stock_factors.py"""
import os
import warnings
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

warnings.filterwarnings('ignore')
TOP, COST = 500, 1e-3


def members(year):
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


cols = {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-01-10']   # keep the first sessions of y+1 so the 12-31 -> next-session return exists (live mask stays year y)
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue   # need a year of history; ticker reused or gone by February: skip
        cols.setdefault('c', {})[(tk, y)] = b.adj_close
        cols.setdefault('ibs', {})[(tk, y)] = (b.close - b.low) / (b.high - b.low)
        cols.setdefault('dv', {})[(tk, y)] = b.close * b.volume
print('loaded', len(cols['c']), 'ticker-years')


def panel(k):
    """date x ticker, each ticker live only inside its member year(s)."""
    out = {}
    for (tk, y), s in cols[k].items():
        out.setdefault(tk, []).append(s if k != 'live' else s)
    return pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in out.items()}).sort_index()


c, ibs, dv = panel('c'), panel('ibs'), panel('dv')
live = pd.DataFrame(False, c.index, c.columns)
for (tk, y) in cols['c']:
    live.loc[f'{y}-01-01':f'{y}-12-31', tk] = True
c = c['2016-01-01':]
r = c.pct_change(fill_method=None).shift(-1)   # next day's return, decided at today's close
live = live.reindex(c.index).fillna(False) & r.notna()
lr = np.log(c)
gain = c.diff().clip(lower=0).rolling(14).mean(); loss = (-c.diff()).clip(lower=0).rolling(14).mean()
F = {
    'mom12-1': lr.shift(21) - lr.shift(252), 'mom6-1': lr.shift(21) - lr.shift(126), 'mom3-1': lr.shift(21) - lr.shift(63),
    'rev1m': -(lr - lr.shift(21)), 'rev1w': -(lr - lr.shift(5)), 'hi52': c / c.rolling(252).max(),
    'sma200': c / c.rolling(200).mean(), 'lowvol': -c.pct_change().rolling(60).std(),
    'highvol': c.pct_change().rolling(60).std(), 'lottery': -c.pct_change().rolling(21).max(),
    'rsi_low': -(100 - 100 / (1 + gain / loss)), 'ibs_low': -ibs.reindex(c.index),
    'vol_surge': dv.reindex(c.index).rolling(5).mean() / dv.reindex(c.index).rolling(60).mean(),
}
ew = r.where(live).mean(axis=1).shift(1)   # earned-day label (r is next day's return)


def book(score, q, side, every):
    """daily return of the equal-weight top (side=1) or bottom (side=-1) q-fraction, rebalanced every `every` days."""
    s = score.where(live)
    rk = s.rank(axis=1, pct=True)
    w = ((rk >= 1 - q) if side > 0 else (rk <= q)).astype(float)
    w = w.div(w.sum(axis=1), axis=0)
    w = w.iloc[::every].reindex(w.index).ffill().where(live, 0)
    w = w.div(w.sum(axis=1), axis=0).fillna(0)
    return ((w * r.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * COST).shift(1)   # labelled by the session it is earned


def shp(x):
    return x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan


def cagr(x):
    return (1 + x).prod() ** (252 / len(x)) - 1


rows = []
for name, f in F.items():
    for q in (.1, .2):
        for every in (5, 21):
            lo = book(f, q, -1, every)['2017':]
            hi = book(f, q, 1, every)['2017':]
            for leg, x in (('top', hi), ('bottom', lo), ('spread', hi - lo)):
                row = dict(f=name, q=q, every=every, leg=leg)
                for per, sl in (('IS', slice('2017', '2021')), ('OOS', slice('2022', None))):
                    xs = x[sl]; ex = xs - ew[sl] if leg != 'spread' else xs
                    row |= {f'{per}_shp': shp(xs), f'{per}_cagr': cagr(xs), f'{per}_xs': shp(ex)}
                rows.append(row)
df = pd.DataFrame(rows)
_tmp = str('/app/engine/.cache/stock_factors.parquet') + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, '/app/engine/.cache/stock_factors.parquet')
e = ew['2017':]
print(f"EW universe: IS Shp {shp(e[:'2021']):.2f} CAGR {cagr(e[:'2021']) * 100:.1f}% | OOS Shp {shp(e['2022':]):.2f} "
      f"CAGR {cagr(e['2022':]) * 100:.1f}%")
print(f"{len(df)} books; excess-Sharpe IS vs OOS rank corr {df.IS_xs.rank().corr(df.OOS_xs.rank()):+.2f}; "
      f"positive excess OOS {(df.OOS_xs > 0).mean() * 100:.0f}%")
pd.set_option('display.width', 200)
print(df.sort_values('IS_xs', ascending=False).head(15).round(3).to_string(index=False))
print(df.sort_values('OOS_xs', ascending=False).head(10).round(3).to_string(index=False))
