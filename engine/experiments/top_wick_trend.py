"""Top-wick overnight signal (green day, upper wick >= 50%) split by the stock's trend: close above/below its 50d and 200d
mean. 2026-12-19 follow-up to top_wick_overnight.py. Raw and excess (minus the ticker's mean) forward returns from the
signal close: next open, 3/10/40 sessions; all green days and all days as baselines. Pooled means, t clustered by date
(40d t also scaled by 1/sqrt(40): overlapping windows).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/top_wick_trend.py"""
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
    df['f0'] = df.gap
    for k in (0, 3, 10, 40):
        df[f'x{k}'] = df[f'f{k}'] - df.groupby('tk')[f'f{k}'].transform('mean')
    sig = df.green & (df.w >= .5)
    for tr in ('up50', 'up200'):
        rows = []
        for lab, m in (('all days', True), ('green any wick', df.green), ('green wick >= 50%', sig)):
            for t in (True, False):
                g = df[m & (df[tr] == t)]
                r = {'set': lab, 'trend': 'up' if t else 'down', 'n': len(g)}
                for k in (0, 3, 10, 40):
                    r[f'raw {k}d %'] = g[f'f{k}'].mean() * 100
                    r[f'ex {k}d bp'] = g[f'x{k}'].mean() * 1e4
                r['t ex0'] = tstat(g.x0, g.day)
                # 40-session windows overlap across signal days (date clustering only handles same-day): t scaled by 1/sqrt(40)
                r['t ex40'] = tstat(g.x40.dropna(), g.day[g.x40.notna()]) / 40 ** .5
                r.update({f'ex40 {a[2:]}-{b[2:]}': g.x40[(g.day >= a) & (g.day <= b + '-12-31')].mean() * 1e4 for a, b in ERAS})
                rows.append(r)
        print(f'\n=== stocks, trend = close vs {tr[2:]}d mean (0d = next open)')
        print(pd.DataFrame(rows).round(2).to_string(index=False))


if __name__ == '__main__':
    run()
