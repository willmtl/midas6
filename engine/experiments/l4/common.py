# Shared event-return summary for the List 4 tests: never just the mean; IS 2020-23 / OOS 2024+ / pre-2020 and tails.
import numpy as np, pandas as pd
def line(name, r):
    """r: Series of returns in bp indexed by event date."""
    r = r.dropna()
    if not len(r): return f'{name:34s} n 0'
    t = r.mean() / r.std() * len(r) ** .5 if len(r) > 2 and r.std() > 0 else np.nan
    k = max(1, len(r) // 20); trim = r.drop(r.abs().nlargest(k).index)
    part = lambda a, b: r[(r.index >= a) & (r.index < b)]
    seg = ' '.join(f'{lab} {p.mean():+6.1f}/{p.median():+6.1f} n{len(p)}' for lab, p in
                   (('pre20', part('1900', '2020')), ('IS', part('2020', '2024')), ('OOS', part('2024', '2100'))))
    return (f'{name:34s} n {len(r):4d} mean {r.mean():+6.1f} med {r.median():+6.1f} t {t:+5.2f} win {(r > 0).mean():4.0%} '
            f'ex-top5%|abs| {trim.mean():+6.1f} | {seg}')
