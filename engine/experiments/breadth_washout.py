"""Options-flow post (Reddit r/options "I ran millions of backtests ... options flow", 2026): of its 8 patterns only two use
public data. "Breadth washout": under 28% of liquid stocks above their 50-day average, buy calls on liquid leaders, hold 10
days. "Bear puts": core leaders below the 50-day, volatility elevated, breadth not washed out, puts held 5 days. Top 500
by dollar volume (xs_cgo.py loader) for breadth; QQQ and the top-50 dollar-volume names' equal-weight next 5/10-day return
after signal days vs all days, both halves; first day of each episode only for t (no overlap within 10 days).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/breadth_washout.py"""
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
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('v', b.volume * b.close / b.adj_close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
spy = data.bars('SPY', '2016-01-01').adj_close.pct_change().reindex(c.index)
rm = r.where(live).mean(1)
mon = c.index.to_period('M')

br = (c > c.rolling(50).mean()).where(live & c.rolling(50).count().ge(50)).mean(1)
qc = data.bars('QQQ', '2016-01-01').adj_close.reindex(c.index).ffill()
vix = pd.read_csv('engine/.cache/fred/VIXCLS.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].reindex(c.index).ffill().shift()   # prior close: VIX closes at 16:15, after the 16:00 signal
dv = (c * P['v'].reindex(c.index)).where(live).rolling(20).mean()
lead = dv.rank(axis=1, ascending=False) <= 50
print(f"breadth from {br.dropna().index[0].date()}: median {br.median():.0%}, days < 28%: {(br < 0.28).mean():.1%}")
S = {'breadth < 28% (washout, long)': br < 0.28, 'breadth < 20%': br < 0.20,
     'QQQ < 50d & VIX > 20 & breadth >= 28% (bear, short)': (qc < qc.rolling(50).mean()) & (vix > 20) & (br >= 0.28)}
for h in (5, 10):
    fq = qc.shift(-h) / qc - 1
    fl = (c.shift(-h) / c - 1).where(lead.shift(0)).mean(1)
    for lab, s in S.items():
        s = s.fillna(False) & fq.notna()
        first = s & ~s.shift(1, fill_value=False).rolling(h, min_periods=1).max().astype(bool)
        out = []
        for a, b in ((None, None), (None, '2021'), ('2022', None)):
            for nm, f in (('QQQ', fq), ('leaders', fl)):
                x, al = f[a:b][first[a:b]].dropna(), f[a:b].dropna()
                out.append(f"{nm} {x.mean() * 100:+.2f} vs {al.mean() * 100:+.2f} t {(x.mean() - al.mean()) / (x.std() / len(x) ** .5):+.1f} n {len(x)}")
        print(f"next {h:2d}d {lab}: " + ' | '.join(out))
