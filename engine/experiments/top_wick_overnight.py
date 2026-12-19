"""Green day with a big upper wick (>= 50% of the range): buy at the close, sell at the next open? 2026-12-19 follow-up
to no_top_wick_nextday.py (same daily bars, liquidity filter and load()). Per signal: overnight gap minus the ticker's
average night and minus SPY's same night, finer wick buckets, range size, eras; then a nightly equal-weight book of all
signals vs a book of every stock every night (the plain overnight drift), after a per-trade round-trip cost.
Also 3/10/40-session excess from the close. Pooled means, t clustered by date.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/top_wick_overnight.py"""
import concurrent.futures as cf
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.no_top_wick import tstat, ERAS
from engine.experiments.no_top_wick_nextday import load, ETFS


def era_mean(x, day):
    return {f'{a[2:]}-{b[2:]}': round(x[(day >= a) & (day <= b + '-12-31')].mean() * 1e4, 1) for a, b in ERAS}


def book(g, cost):
    """Nightly equal-weight return, cash on nights without a signal; Sharpe, CAGR, nights invested."""
    r = (g.gap - cost).groupby(g.day).mean().reindex(ALL_DAYS, fill_value=0)
    return {'sharpe': r.mean() / r.std() * np.sqrt(252), 'cagr %': ((1 + r).prod() ** (252 / len(r)) - 1) * 100,
            'nights %': (r != 0).mean() * 100}


def run():
    global ALL_DAYS
    files = {}
    for p in sorted(Path(data.ROOT, 'bars').glob('*.parquet')):
        tk, start = p.stem.split('_')[:2]
        if tk not in files or start < files[tk].stem.split('_')[1]:
            files[tk] = p
    with cf.ProcessPoolExecutor(8) as ex:
        df = pd.concat([r for r in ex.map(load, files.values(), chunksize=50) if r is not None], ignore_index=True)
    df = df[df.gap.notna()]
    ALL_DAYS = np.sort(df.day.unique())
    df['gx'] = df.gap - df.groupby('tk').gap.transform('mean')
    df['gs'] = df.gap - df.day.map(df[df.tk == 'SPY'].set_index('day').gap)
    for k in (3, 10, 40):
        df[f'x{k}'] = df[f'f{k}'] - df.groupby('tk')[f'f{k}'].transform('mean')
    for name, e0 in (('stocks', df[~df.tk.isin(ETFS)]), ('SPY/QQQ/IWM/DIA', df[df.tk.isin(ETFS)])):
        gr = e0[e0.green]
        sets = {'all days': e0, 'green, any wick': gr, 'green wick < 50%': gr[gr.w < .5], 'green wick >= 50%': gr[gr.w >= .5],
                '  50-75%': gr[(gr.w >= .5) & (gr.w < .75)], '  75%+': gr[gr.w >= .75],
                '  >=50% small range': gr[(gr.w >= .5) & ~gr.big]}
        rows = []
        for lab, g in sets.items():
            rows.append({'set': lab, 'n': len(g), 'gap bp': g.gap.mean() * 1e4, 'vs avg night': g.gx.mean() * 1e4,
                         't': tstat(g.gx, g.day), 'vs SPY': g.gs.mean() * 1e4, 't spy': tstat(g.gs.dropna(), g.day[g.gs.notna()]),
                         'P up': (g.gap > 0).mean(), **era_mean(g.gx, g.day),
                         **{f'{k}d': g[f'x{k}'].mean() * 1e4 for k in (3, 10, 40)}})
        print(f'\n=== {name}: overnight (close -> next open), bp; 3/10/40d = close-to-close excess vs ticker mean')
        print(pd.DataFrame(rows).round(2).to_string(index=False))
        print(f'--- {name} nightly book, buy at close / sell at open, equal weight, 2017-2026')
        out = {}
        for cost in (0, 2e-4, 5e-4):
            for lab in ('all days', 'green, any wick', 'green wick >= 50%', '  75%+'):
                out[(lab.strip(), f'{cost * 1e4:.0f} bp')] = book(sets[lab], cost)
        print(pd.DataFrame(out).T.round(2).to_string())
        g = sets['green wick >= 50%']
        if name == 'stocks':   # liquidity: is it only in names where the spread eats it?
            for lo, hi in ((20e6, 100e6), (100e6, 500e6), (500e6, 1e15)):
                x = g[(g.dv >= lo) & (g.dv < hi)]
                print(f'  20d $vol {lo / 1e6:.0f}M+: n {len(x)}, vs avg night {x.gx.mean() * 1e4:.1f} bp t {tstat(x.gx, x.day):.2f},',
                      f'vs SPY {x.gs.mean() * 1e4:.1f}, eras {era_mean(x.gx, x.day)}, book 2bp {book(x, 2e-4)}')
        r = g.gap.groupby(g.day).mean()
        print('  wick >= 50% book Sharpe by era (0 bp):',
              {f'{a}-{b}': round(r[(r.index >= a) & (r.index <= b + '-12-31')].pipe(lambda x: x.mean() / x.std() * np.sqrt(252)), 2)
               for a, b in ERAS})


if __name__ == '__main__':
    run()
