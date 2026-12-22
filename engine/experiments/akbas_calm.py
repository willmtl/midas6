"""The calm before the storm (Akbas 2016, JF): abnormally LOW trading volume in the weeks before an earnings
announcement predicts bad news, a negative announcement return and a weaker post-announcement drift (informed traders
with bad news stay out, short-sale constraints). Top 500 universe and earnings dates as in ann_premium_volume.py
(loader copied). Pre-announcement abnormal volume = mean volume over R-11..R-2 / mean over R-60..R-12, known at the
close of R-2 (R = first close after the announcement). Excess return vs the EW universe: R-2 close -> R close
(the event), and R close -> R+20 close (drift), by quintile of pre-volume (cuts on <=2021 events), [<=2021 | 2022+].
Long-only use: skip low-quintile names around earnings (a flagship-style veto).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/akbas_calm.py"""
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
    xs = lc - lew
    xf = xs.ffill()   # delisted before R+20: excess frozen at the last close (held as the EW universe after), not dropped
    for _, x in e.sort_values('report_date').iterrows():
        d = pd.Timestamp(x.report_date)
        if d < idx[70] or d > idx[-22]:
            continue
        R = idx.searchsorted(d) + (x.when != 'BeforeMarket')
        base = vv.iloc[R - 60:R - 11].mean()
        if R + 21 >= len(idx) or not live[tk].iloc[R] or not base > 0 or pd.isna(xs.iloc[R - 2]) or pd.isna(xf.iloc[R + 20]):
            continue
        ev.append(dict(tk=tk, R=idx[R], pv=np.log(vv.iloc[R - 11:R - 1].mean() / base),
                       pre_ret=xs.iloc[R - 2] - xs.iloc[R - 12], event=xs.iloc[R] - xs.iloc[R - 2], drift=xf.iloc[R + 20] - xs.iloc[R]))
E = pd.DataFrame(ev).set_index('R').sort_index().dropna()
cuts = E.pv[:'2021'].quantile([.2, .4, .6, .8]).values
E['q'] = np.searchsorted(cuts, E.pv) + 1
print(f"events {len(E)}, pre-volume quintile cuts (log) {cuts.round(2)}")


def show(x):
    return f"{x.mean() * 1e4:+6.1f}bp t {x.mean() / x.std() * np.sqrt(len(x)):+5.1f} n {len(x):5d}"


for col in ('event', 'drift', 'pre_ret'):
    print(f"\n{col} (excess log return)   [<=2021 | 2022+]")
    for q in range(1, 6):
        x = E[col][E.q == q]
        print(f"  pre-volume Q{q}{' (calm)' if q == 1 else ' (loud)' if q == 5 else '       '} | {show(x[:'2021'])} | {show(x['2022':])}")
    d = E[col][E.q == 1].groupby(level=0).mean() - E[col][E.q == 5].groupby(level=0).mean()
    print(f"  Q1 - Q5 same-day pairs | {show(d[:'2021'].dropna())} | {show(d['2022':].dropna())}")
# control for the pre-announcement return (low volume often follows a drift down): within pre_ret terciles
E['rq'] = pd.qcut(E.pre_ret, 3, labels=False)
print("\nevent return Q1 - Q5 within pre-return terciles [<=2021 | 2022+]")
for k in range(3):
    a, b = E[(E.rq == k) & (E.q == 1)].event, E[(E.rq == k) & (E.q == 5)].event
    print(f"  pre-return tercile {k}: Q1 {a[:'2021'].mean() * 1e4:+.1f} Q5 {b[:'2021'].mean() * 1e4:+.1f} | Q1 {a['2022':].mean() * 1e4:+.1f} Q5 {b['2022':].mean() * 1e4:+.1f} bp")
