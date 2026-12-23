"""Altimetry (Joel Litman / Rob Spivey) on MarketBeat, video lBnUjkG25pI, 2026-12-23: AI capex is not over, "buy the
dip" in names down 38-50% from their highs once they have "leveled off" (buy URI, DELL, MTZ; avoid CRWV, ORCL). Their
edge is uniform-accounting ROA, which we do not have, so this tests only the price rule they lean on, point-in-time:
each January the top 500 US stocks by dollar volume (stock_factors.members, delisted names included). Event = a member
stock's close at least DD below its 252-session high and (variant 'flat') not lower than 21 sessions ago; one event per
ticker per 126 sessions. Forward 126 / 252-session total return minus SPY's; delisted names close at their last bar.
Baseline = every member stock every 21 sessions. Tails split per the no-average rule; IS 2017-2021 | OOS 2022+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/altimetry_dip.py"""
import warnings
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

warnings.filterwarnings('ignore')
H, COOL = (126, 252), 126
RULES = {'dd<=-35%': (-.35, False), 'dd<=-35% flat': (-.35, True), 'dd<=-50%': (-.5, False), 'dd<=-50% flat': (-.5, True)}


def members(year):   # same universe as stock_factors.members (importing it runs that whole study)
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:500]]


spy = data.bars('SPY', '2016-01-01').adj_close
first = {}
for y in range(2017, 2027):
    for tk in members(y):
        first.setdefault(tk, set()).add(y)

rows = []
for tk, years in first.items():
    try:
        c = prices(tk, min(years) - 1).adj_close.dropna()
    except Exception:
        continue
    if len(c) < 260:
        continue
    dead = c.index[-1] < spy.index[-1] - pd.Timedelta(days=10)
    s = spy.reindex(c.index).ffill()
    dd = c / c.rolling(252).max() - 1
    flat = (c >= c.shift(21)).values
    member = c.index.year.isin(list(years))

    def row(i, kind):
        j = {h: min(i + h, len(c) - 1) for h in H}
        return dict(tk=tk, d=c.index[i], kind=kind, **{f'x{h}': c.iloc[j[h]] / c.iloc[i] - s.iloc[j[h]] / s.iloc[i]
                                                       if i + h < len(c) or dead else np.nan for h in H})
    for kind, (lvl, need_flat) in RULES.items():
        last = -COOL
        for i in np.flatnonzero(member & (dd.values <= lvl) & (flat | (not need_flat))):
            if i - last >= COOL:
                last = i
                rows.append(row(i, kind))
    rows += [row(i, 'base all') for i in np.flatnonzero(member)[::21]]
df = pd.DataFrame(rows)
print(df.kind.value_counts().to_string())


def stats(x):
    x = x.dropna().sort_values()
    if len(x) < 20:
        return f'n={len(x):5d}'
    k = max(1, len(x) // 20)
    return (f'n={len(x):5d} med {x.median():+6.1%} hit {(x > 0).mean():4.0%} mean {x.mean():+6.1%} '
            f'ex-top5% {x.iloc[:-k].mean():+6.1%} p10 {x.quantile(.1):+6.1%} p90 {x.quantile(.9):+6.1%}')


groups = {k: df.kind == k for k in ['base all', *RULES]}
for h in H:
    print(f'\n== excess vs SPY, {h} sessions ==')
    for name, m in groups.items():
        for per, pm in (('IS ', df.d.dt.year <= 2021), ('OOS', df.d.dt.year >= 2022)):
            print(f'{name:15s} {per} {stats(df.loc[m & pm, f"x{h}"])}')
    print('by year, dd<=-35% flat:')
    for y, g in df[groups['dd<=-35% flat']].groupby(df.d.dt.year):
        print(f'  {y} {stats(g[f"x{h}"])}')

print('\n== the video\'s names, last bar ==')
for tk in ('URI', 'DELL', 'MTZ', 'CRWV', 'ORCL'):
    c = data.bars(tk, '2025-01-01').adj_close
    print(f'{tk:5s} {c.index[-1]:%Y-%m-%d} close {c.iloc[-1]:8.2f} vs 252d high {c.iloc[-1] / c.iloc[-252:].max() - 1:+6.1%} '
          f'21d {c.iloc[-1] / c.iloc[-22] - 1:+6.1%}')
