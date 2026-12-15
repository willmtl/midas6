"""Book volume events on SPY / QQQ daily bars 2017-2026 (data.bars history), forward 5 / 20 sessions after the close,
non-overlapping (an event within the horizon of the previous one is skipped), vs every-h-th-day baseline.
- capitulation: down > 2% on volume > 2x the 50-day average (Wyckoff selling climax).
- low-volume pullback: close > SMA50, 3 down closes in a row, each on volume below the 50-day average (Wyckoff/O'Neil
  "healthy pullback").
- distribution cluster: >= 5 distribution days (down > 0.2% on volume above the prior day) in the last 25 (O'Neil, IBD).
- follow-through day: day 4+ of a rally attempt from a 25-day low, up > 1.25% on volume above the prior day (O'Neil).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/volume_events.py"""
import numpy as np
import pandas as pd
from engine import data


def fwd(ev, c, h):
    out, last = [], None
    for d in ev[ev].index:
        i = c.index.get_loc(d)
        if i + h >= len(c) or (last is not None and i < last + h):
            continue
        out.append((d, c.iloc[i + h] / c.iloc[i] - 1)); last = i
    return pd.Series(dict(out), dtype=float)


for tk in ('SPY', 'QQQ'):
    b = data.bars(tk, '2016-01-01')
    f = b.adj_close / b.close
    c, v = b.adj_close, b.volume / f
    r = c.pct_change()
    av = v.rolling(50).mean().shift()
    dn3 = (r < 0) & (v < av)
    dist = ((r < -.002) & (v > v.shift())).rolling(25).sum()
    low = c.rolling(25).min()
    lowd = pd.Series(np.where(c == low, np.arange(len(c)), np.nan), c.index).ffill()
    E = {'capitulation (down >2%, vol >2x)': (r < -.02) & (v > 2 * av),
         'low-volume pullback in uptrend': (c > c.rolling(50).mean()) & dn3 & dn3.shift(1, fill_value=False) & dn3.shift(2, fill_value=False),
         'distribution cluster (>=5 in 25)': (dist >= 5) & (dist.shift() < 5),
         'follow-through day': (np.arange(len(c)) - lowd >= 3) & (r > .0125) & (v > v.shift()) & (c.rolling(25).min().shift(4) == c.rolling(25).min())}
    E = {k: e['2017':] for k, e in E.items()}
    print(tk)
    for h in (5, 20):
        base = c['2017':].iloc[::h].pct_change(fill_method=None).shift(-1).dropna()
        print(f"  {h}d baseline {base.mean() * 100:+.2f}% (sd {base.std() * 100:.2f})")
        for k, e in E.items():
            x = fwd(e, c, h)
            t = (x.mean() - base.mean()) / (x.std() / np.sqrt(len(x))) if len(x) > 2 else np.nan
            print(f"  {h}d {k:34s} {x.mean() * 100:+.2f}% t vs base {t:+.1f} n {len(x):3d} | hit {(x > 0).mean():.0%}"
                  f" | <=2021 {x[:'2021'].mean() * 100:+.2f}% n {len(x[:'2021'])} | 2022+ {x['2022':].mean() * 100:+.2f}% n {len(x['2022':])}")
