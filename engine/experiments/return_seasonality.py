"""Cross-sectional return seasonality (Heston & Sadka 2008, JFE "Seasonality in the cross-section of stock returns";
Keloharju, Linnainmaa & Nyberg 2016, JF "Return seasonalities"): a stock's return in the same calendar month of past
years predicts its return this month; its average return in the other months predicts it with the opposite sign.
Top 500 by dollar volume each January (pairs_ggr.py universe), monthly adjusted closes with 5 years of history
before each membership year. Signals at month end for next month m: same-month mean over the last 1 / up to 5 years
(>= 3 needed for the 5-year one), and the other-month mean over the same years (Keloharju control). Quintile sorts,
equal weight, Q5 = high signal; mean next-month %, t [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/return_seasonality.py"""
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


cols = {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 6)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-02-01']   # keep January: a December member's next-month return even if it leaves the top 500
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close),):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']
live = P['live'].reindex(c.index).fillna(False).astype(bool)
mr = c[c.index < c.index[-1].to_period('M').to_timestamp()].resample('ME').last().pct_change(fill_method=None)   # drop the (possibly partial) last month
alive = live.resample('ME').last()
nxt = mr.shift(-1).where(alive)
lags = [mr.shift(12 * k - 1) for k in range(1, 6)]   # at month end t: return in month t+1-12k
same5 = pd.concat(lags).groupby(level=0).mean().where(sum(x.notna() for x in lags) >= 3)
all5 = mr.rolling(60).mean()   # months t-59..t
other5 = (all5 * 60 - same5 * 5) / 55


def row(lab, sig):
    sig = sig.where(alive & nxt.notna())['2017':]
    q = sig.rank(axis=1, pct=True).mul(5).clip(upper=4.999).floordiv(1)
    Q = pd.DataFrame({k: nxt.where(q == k).mean(1) for k in range(5)})['2017':].dropna()
    ls = Q[4] - Q[0]
    print(f"  {lab:28s} n {len(Q)} quintiles " + ' '.join(f"{Q[k].mean() * 100:+.2f}" for k in range(5)) + "  Q5-Q1 " +
          ' | '.join(f"{s.mean() * 100:+.2f}% t {s.mean() / s.std() * len(s) ** .5:+.1f}" for s in (ls, ls[:'2021'], ls['2022':])))


print("mean next-month return %, Q5 = high signal  [all | <=2021 | 2022+]")
row('same month, last year', lags[0])
row('same month, 5-year mean', same5)
row('other months, 5-year mean', other5)
row('same minus other, 5-year', same5 - other5)
