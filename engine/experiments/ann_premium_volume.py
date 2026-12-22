"""Earnings announcement premium and trading volume (Frazzini & Lamont 2007; Barber, De George, Lehavy & Trueman 2013):
stocks earn a premium around scheduled earnings, concentrated in names whose past announcements drew high abnormal volume.
Top 500 by dollar volume each January (volume_batch.py universe), EODHD report dates. Reaction day R = report date
(BeforeMarket) or the next session (AfterMarket / unknown). Windows: pre (close R-6 to close R-1, no announcement risk)
and full (close R-6 to close R). Volume split: mean abnormal volume of the stock's previous 4 announcements,
abnormal = volume R-1..R+1 / mean volume R-60..R-11; terciles with thresholds from the IS (<= 2021) events.
Per event: return minus the equal-weight universe over the same window, 10 bp a side. Mean, t, n [IS | OOS 2022+],
then a daily book (equal weight of open events, else cash) vs the equal-weight universe.
Also: post-earnings drift (close R+1 to R+61) by abnormal volume at the announcement x reaction sign
(Garfinkel & Sokobin 2006, volume-based PEAD).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/ann_premium_volume.py"""
import warnings
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

warnings.filterwarnings('ignore')
COST = 2e-3


def members(year):
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            g = pd.DataFrame(g)
            g = g[g['T'].str.fullmatch(r'[A-Z]{1,5}') & (g.c >= 5)]
            return list(g.assign(dv=g.c * g.v).nlargest(500, 'dv')['T'])
    return []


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
c = P['c']['2016':]; v = P['v'].reindex(c.index); idx = c.index
live = P['live'].reindex(idx).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
ew = r.where(live).mean(axis=1).fillna(0)
lew = np.log1p(ew).cumsum()
print('tickers', c.shape[1])

ev = []
for tk in c.columns:
    try:
        e = data.earnings(tk)
    except Exception:
        continue
    lc, vv = np.log(c[tk]), v[tk]
    prev, xf = [], (lc - lew).ffill()   # delisted inside the drift window: excess frozen at the last close, not dropped
    for _, x in e.sort_values('report_date').iterrows():
        d = pd.Timestamp(x.report_date)
        if d < idx[70] or d > idx[-3]:
            continue
        R = idx.searchsorted(d) + (x.when != 'BeforeMarket')
        if R + 1 >= len(idx) or pd.isna(lc.iloc[R - 6]) or pd.isna(lc.iloc[R]):
            continue
        base = vv.iloc[R - 60:R - 10].mean()
        ab = vv.iloc[R - 1:R + 2].mean() / base if base > 0 else np.nan
        if live[tk].iloc[R] and len(prev) >= 4:
            ev.append(dict(tk=tk, R=idx[R], s=R - 6, hv=np.nanmean(prev[-4:]),
                           pre=lc.iloc[R - 1] - lc.iloc[R - 6] - (lew.iloc[R - 1] - lew.iloc[R - 6]) - COST,
                           full=lc.iloc[R] - lc.iloc[R - 6] - (lew.iloc[R] - lew.iloc[R - 6]) - COST,
                           ab=ab, react=lc.iloc[R] - lc.iloc[R - 1] - (lew.iloc[R] - lew.iloc[R - 1]),
                           post=xf.iloc[R + 61] - xf.iloc[R + 1] - COST
                           if R + 61 < len(idx) else np.nan))
        prev.append(ab)
E = pd.DataFrame(ev).set_index('R').sort_index()
q = E.hv[:'2021'].quantile([1 / 3, 2 / 3]).values
E['grp'] = np.where(E.hv <= q[0], 'low', np.where(E.hv <= q[1], 'mid', 'high'))
print(f"events {len(E)}, past abnormal-volume tercile cuts {q.round(2)}")


def show(x):
    return f"{x.mean() * 1e4:+6.1f}bp t {x.mean() / x.std() * np.sqrt(len(x)):+5.1f} n {len(x):5d}"


for w in ('pre', 'full'):
    for g in ('all', 'low', 'mid', 'high'):
        x = E[w] if g == 'all' else E[w][E.grp == g]
        print(f"{w:4s} {g:4s} | {show(x[:'2021'])} | {show(x['2022':])}")

# daily book: equal weight across open 'pre' windows of the high group (days s+1..R-1), cash otherwise
for g in ('all', 'high'):
    H = E if g == 'all' else E[E.grp == g]
    pos = pd.DataFrame(0.0, idx, c.columns)
    for R, x in H.iterrows():
        i = idx.get_loc(R)
        pos.iloc[x.s:i - 1, pos.columns.get_loc(x.tk)] = 1
    n = pos.sum(axis=1)
    book = (pos.shift().fillna(0) * r.fillna(0)).sum(axis=1) / n.shift().replace(0, np.nan)
    book = (book.fillna(0) - pos.diff().abs().sum(axis=1).div(n.replace(0, np.nan)).fillna(0) * COST / 2)['2017':]
    for per, sl in (('IS', slice('2017', '2021')), ('OOS', slice('2022', None))):
        b, u = book[sl], ew['2017':][sl]
        xs = b - u
        print(f"book pre {g:4s} {per}: CAGR {((1 + b).prod() ** (252 / len(b)) - 1) * 100:5.1f}% Shp "
              f"{b.mean() / b.std() * 252 ** .5:.2f} vs EW {((1 + u).prod() ** (252 / len(u)) - 1) * 100:5.1f}%; "
              f"excess Shp {xs.mean() / xs.std() * 252 ** .5:+.2f}, invested {(n[sl] > 0).mean():.0%}")

# volume-based drift (Garfinkel & Sokobin 2006; Gervais et al. 2001): close R+1 -> R+61 by announcement abnormal volume
# tercile (cuts on IS events) x reaction sign (excess return on day R)
qa = E.ab[:'2021'].quantile([1 / 3, 2 / 3]).values
E['ag'] = np.where(E.ab <= qa[0], 'low', np.where(E.ab <= qa[1], 'mid', 'high'))
print(f"post-earnings drift R+1..R+61 vs EW, abnormal-volume cuts {qa.round(2)}")
for sg, m in (('all', E.react.notna()), ('up', E.react > 0), ('down', E.react < 0)):
    for g in ('low', 'mid', 'high'):
        x = E.post[m & (E.ag == g)].dropna()
        print(f"post {sg:4s} {g:4s} | {show(x[:'2021'])} | {show(x['2022':])}")
