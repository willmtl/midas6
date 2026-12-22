"""Daily candle closing at/near its high: what does the exact next day do? 2026-12-19 follow-up to no_top_wick.py.
Polygon daily bars (cache: every ticker in engine/.cache/bars, longest file each, 2017-2026, split-adjusted), days with close
>= $5 and 20d mean dollar volume >= $20M. Green day (close > open), upper wick = (high-close)/(high-low) bucket.
Next day: close-to-close, gap (open vs close), open-to-close, P(up), P(next high > today's high); close-to-close also minus
the ticker's mean day and minus SPY's next day. Pooled means, t clustered by date.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/no_top_wick_nextday.py"""
import concurrent.futures as cf
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.no_top_wick import tstat, wick_bucket, ERAS

ETFS = ('SPY', 'QQQ', 'IWM', 'DIA')


def load(path):
    d = pd.read_parquet(path)
    if len(d) < 300:
        return None
    o, h, l, c = (d[f'adj_{k}'] for k in ('open', 'high', 'low', 'close'))
    dv = (d.close * d.volume).rolling(20).mean()
    liq = (d.close >= 5) & (dv >= 20e6)
    rng = h - l
    f = pd.DataFrame({'tk': path.stem.rsplit('_', 2)[0], 'day': d.index, 'green': c > o, 'dv': dv.values, 'w': (h - c) / rng.where(rng > 0),
                      'uw': (h - np.maximum(o, c)) / rng.where(rng > 0), 'body': (c - o).abs() / rng.where(rng > 0), 'r10': c / c.shift(10) - 1,
                      'big': rng / c >= (rng / c).rolling(60).median().shift(1),
                      'up50': (c > c.rolling(50).mean()).values, 'up200': (c > c.rolling(200).mean()).values,
                      'cc': c.shift(-1) / c - 1, 'gap': o.shift(-1) / c - 1, 'oc': c.shift(-1) / o.shift(-1) - 1,
                      'hh': (h.shift(-1) > h).astype(float), 'oh': (o.shift(-1) > h).astype(float),
                      **{f'f{k}': c.shift(-k) / c - 1 for k in (3, 10, 40)}})
    f = f.replace([np.inf, -np.inf], np.nan)   # zero adjusted prices in a few files
    f = f[liq & (f.cc.abs() < 1)].reset_index(drop=True)   # |day| >= 100% = bad adjusted print
    f['ex'] = f.cc - f.cc.mean()   # mean over the tradable days only
    return f


def run():
    files = {}
    for p in sorted(Path(data.ROOT, 'bars').glob('*.parquet')):   # longest history per ticker
        tk, start, end = p.stem.rsplit('_', 2)
        span = pd.Timestamp(end) - pd.Timestamp(start)
        if tk not in files or span > files[tk][1]:
            files[tk] = (p, span)
    with cf.ProcessPoolExecutor(8) as ex:
        df = pd.concat([r for r in ex.map(load, [v[0] for v in files.values()], chunksize=50) if r is not None], ignore_index=True)
    spy = df[df.tk == 'SPY'].set_index('day').cc
    df['vs_spy'] = df.cc - df.day.map(spy)
    df['wb'] = wick_bucket(df.w)
    print('tickers', df.tk.nunique(), 'rows', len(df))
    for name, e0 in (('stocks', df[~df.tk.isin(ETFS)]), ('SPY/QQQ/IWM/DIA', df[df.tk.isin(ETFS)])):
        for lab, e1 in (('all green days', e0[e0.green]), ('green days, range >= 60d median', e0[e0.green & e0.big])):
            rows = []
            for k, g in list(e1.groupby('wb', observed=True)) + [('all days', e0)]:
                rows.append({'wick': k, 'n': len(g), 'cc bp': g.cc.mean() * 1e4, 'vs own': g.ex.mean() * 1e4,
                             't': tstat(g.ex, g.day), 'vs SPY': g.vs_spy.mean() * 1e4, 't spy': tstat(g.vs_spy.dropna(), g.day[g.vs_spy.notna()]),
                             'gap bp': g.gap.mean() * 1e4, 'o-c bp': g.oc.mean() * 1e4, 'P up': (g.cc > 0).mean(), 'P hh': g.hh.mean(),
                             **{f'{a[2:]}-{b[2:]}': g.ex[(g.day >= a) & (g.day <= b + '-12-31')].mean() * 1e4 for a, b in ERAS}})
            print(f'\n=== {name}, {lab}: next day')
            print(pd.DataFrame(rows).round(2).to_string(index=False))


if __name__ == '__main__':
    run()
