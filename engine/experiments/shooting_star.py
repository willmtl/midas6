"""Big top wick as a bearish reversal (shooting star)? 2026-12-19 follow-up to top_wick_trend.py. Stocks, either colour:
upper wick (high - max(open, close)) >= 50% / 66% of the range, body <= 30%, after a rally (10-session gain >= 10%, or
close above the 50d mean). Excess (minus the ticker's own mean) next day close-to-close and 3/10/40 sessions, P(down
next day), eras; red vs green star. Pooled means, t clustered by date.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/shooting_star.py"""
import concurrent.futures as cf
from pathlib import Path
import pandas as pd
from engine import data
from engine.experiments.no_top_wick import tstat, ERAS
from engine.experiments.no_top_wick_nextday import load, ETFS


def run():
    files = {}
    for p in sorted(Path(data.ROOT, 'bars').glob('*.parquet')):
        tk, start = p.stem.split('_')[:2]
        if tk not in files or start < files[tk].stem.split('_')[1]:
            files[tk] = p
    with cf.ProcessPoolExecutor(8) as ex:
        df = pd.concat([r for r in ex.map(load, files.values(), chunksize=50) if r is not None], ignore_index=True)
    df = df[~df.tk.isin(ETFS)]
    df['f1'] = df.cc
    for k in (1, 3, 10, 40):
        df[f'x{k}'] = df[f'f{k}'] - df.groupby('tk')[f'f{k}'].transform('mean')
    rows = []
    for ctx, c in (('any', df.cc.notna()), ('above 50d', df.up50), ('10d run-up >= 10%', df.r10 >= .1)):
        sets = {'all days': c, 'star 50%': c & (df.uw >= .5) & (df.body <= .3), 'star 66%': c & (df.uw >= .66) & (df.body <= .3)}
        sets.update({'star 50% red': sets['star 50%'] & ~df.green, 'star 50% green': sets['star 50%'] & df.green})
        for lab, m in sets.items():
            g = df[m]
            r = {'context': ctx, 'set': lab, 'n': len(g), 'P down 1d': (g.cc < 0).mean()}
            for k in (1, 3, 10, 40):
                x = g[f'x{k}'].dropna()
                r[f'ex {k}d bp'] = x.mean() * 1e4
                r[f't {k}d'] = tstat(x, g.day[x.index])
            r.update({f'1d {a[2:]}-{b[2:]}': g.x1[(g.day >= a) & (g.day <= b + '-12-31')].mean() * 1e4 for a, b in ERAS})
            rows.append(r)
    print(pd.DataFrame(rows).round(2).to_string(index=False))


if __name__ == '__main__':
    run()
