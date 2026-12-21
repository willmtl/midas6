"""Volume lead-lag (Chordia & Swaminathan 2000, JF "Trading volume and cross-autocorrelations in stock returns"):
returns of high-volume stocks lead those of low-volume stocks, which adjust slowly to market news. Top 500 by dollar
volume (pairs_ggr.py universe); each day stocks are split by their trailing 63-day mean dollar volume (no shares
outstanding here, so no turnover), top vs bottom tercile. Weekly (5-day) EW portfolio returns. Slope t of next week's
low-volume return on this week's high-volume return, controlling for the low-volume portfolio's own lag; then a book:
hold the low-volume portfolio next week only when the high-volume portfolio rose this week, vs always holding it.
CAGR / Sharpe [all | <=2021 | 2022+], 5 bp per switch.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/volume_leadlag.py"""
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
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('v', b.volume * b.close / b.adj_close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
dv = (c * P['v'].reindex(c.index)).rolling(63).mean().shift()
r = c.pct_change(fill_method=None).where(live)
rk = dv.where(live & r.notna()).rank(axis=1, pct=True)
hi, lo = r.where(rk > 2 / 3).mean(1), r.where(rk < 1 / 3).mean(1)
W = pd.DataFrame({'hi': hi, 'lo': lo})['2017':].dropna()
W = W.iloc[:len(W) // 5 * 5]   # drop a partial last week
W =(1 + W).groupby(np.arange(len(W)) // 5).prod() - 1
W.index = pd.DataFrame({'hi': hi})['2017':].dropna().index[::5][:len(W)]
X = pd.DataFrame({'y': W.lo.shift(-1), 'hi': W.hi, 'lo': W.lo}).dropna()


def ols_t(d):
    A = np.c_[np.ones(len(d)), d.hi, d.lo]
    b, *_ = np.linalg.lstsq(A, d.y, rcond=None)
    e = d.y - A @ b
    cov = np.linalg.inv(A.T @ A) * (e ** 2).sum() / (len(d) - 3)
    return b[1] / cov[1, 1] ** .5, b[2] / cov[2, 2] ** .5


print('weeks', len(X), X.index[0].date(), '..', X.index[-1].date())
for lab, d in (('all', X), ('<=2021', X[:'2021']), ('2022+', X['2022':])):
    th, tl = ols_t(d)
    print(f"  {lab:7s} next low-vol week on: high-vol t {th:+.1f}, own lag t {tl:+.1f}; corr(hi, next lo) {d.hi.corr(d.y):+.2f}")


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (50.4 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 50.4 ** .5:+.2f}"   # 252 / 5 five-session blocks a year
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


pos = (X.hi > 0).astype(float)
print(f"  hold low-vol always        {show(X.y)}")
print(f"  hold low-vol after hi up   {show(pos * X.y - pos.diff().abs().fillna(0) * 5e-4)}  in {pos.mean():.0%}")
print(f"  hold high-vol always       {show(X.hi.shift(-1).dropna())}")
