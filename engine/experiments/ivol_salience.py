"""Two monthly cross-sectional anomalies on the top 500 stocks by dollar volume (pairs_ggr.py universe), 2017-2026:
- Idiosyncratic volatility puzzle (Ang, Hodrick, Xing & Zhang 2006, JF): high last-month residual vol vs SPY (CAPM
  residual sd of daily returns) earns less next month.
- Salience theory (Cosemans & Frehen 2021, JFE "Salience theory and stock prices"): each day's salience
  s = |r_i - r_m| / (|r_i| + |r_m| + 0.1), r_m = equal-weight universe; days ranked by s within the month (k = 1 most
  salient), weight d^k (d = 0.7) normalised to mean 1; ST = cov(weight, r). High ST (salient upside) earns less.
Month-end quintile sort among live members, equal-weight next-month return; Q1 = low signal. Long-short Q1 - Q5 and
long-only Q1 - EW. Mean monthly %, t [all | <=2021 | 2022+]. No cost (monthly, ~1 bp a side is noise here).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/ivol_salience.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP, D = 500, 0.7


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
        b = b[b.index < f'{y + 1}-02-01']   # through next January: a December formation needs next month's return even if the name leaves the list
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close),):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
spy = data.bars('SPY', '2016-01-01').adj_close.pct_change().reindex(c.index)
rm = r.where(live).mean(1)
mon = c.index.to_period('M')


def ivol(g):
    x = spy.loc[g.index]
    b = g.apply(lambda y: np.cov(y, x)[0, 1]) / x.var()
    return (g - np.outer(x - x.mean(), b) - g.mean()).std().where(g.notna().sum() >= 15)


def salience(g):
    m = rm.loc[g.index]
    s = g.sub(m, axis=0).abs() / (g.abs().add(m.abs(), axis=0) + .1)
    w = D ** s.rank(ascending=False)
    w = w / w.mean()
    return ((w - 1) * g.sub(g.mean())).mean().where(g.notna().sum() >= 15)


nxt = (1 + r).groupby(mon).prod(min_count=1) - 1   # no prices in a month = NaN, not a 0% return
if c.index[-1] < c.index[-1] + pd.offsets.BMonthEnd(0):
    nxt.iloc[-1] = np.nan                           # partial last month: not a full next-month return
nxt = nxt.shift(-1).where(live.groupby(mon).last())   # alive at formation; a delisting month's return stays
alive = live.groupby(mon).last()
print("Q1 = low signal; mean next-month return %  [all | <=2021 | 2022+]")
for lab, f in (('IVOL', ivol), ('salience ST', salience)):
    sig = r.groupby(mon).apply(f).where(alive)
    q = sig.rank(axis=1, pct=True).mul(5).clip(upper=4.999).floordiv(1)
    Q = pd.DataFrame({k: nxt.where(q == k).mean(1) for k in range(5)}).dropna()
    Q = Q.loc['2017':]
    ew = nxt.where(sig.notna()).mean(1).reindex(Q.index)
    Q.index = Q.index.to_timestamp()
    ew.index = Q.index
    print(f"{lab}: n months {len(Q)}  quintiles " + ' '.join(f"{Q[k].mean() * 100:+.2f}" for k in range(5)))
    for bl, x in (('Q1-Q5', Q[0] - Q[4]), ('Q1-EW', Q[0] - ew), ('Q5-EW', Q[4] - ew)):
        print(f"  {bl}  " + ' | '.join(f"{s.mean() * 100:+.2f}% t {s.mean() / s.std() * len(s) ** .5:+.1f}" for s in (x, x[:'2021'], x['2022':])))
