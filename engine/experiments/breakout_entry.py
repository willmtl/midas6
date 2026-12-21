"""When to buy after a brand search breakout: entry day vs the Google Trends spike week (Monday = day 0).
Days 0-4 are inside the spike week: tradable only by watching real-time Trends (the weekly list closes Sunday).
Day 5 = next Monday, the study's default entry. Returns 60 trading days, minus SPY; best high and targets raw.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/breakout_entry.py"""
import contextlib
import io
import runpy

import numpy as np
import pandas as pd

from engine import data

with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path('engine/experiments/brand_trend_earnings.py')
R, spy = g['R'], g['spy']
OFFSETS = [-5, 0, 1, 2, 3, 4, 5, 10, 15, 20]   # trading days from the spike week's Monday


def stats(px, hi, lo, s, i):
    if i < 0 or i + 60 >= len(px):
        return None
    h, l = hi[i + 1:i + 61] / px[i] - 1, lo[i + 1:i + 61] / px[i] - 1
    stop = np.flatnonzero(l <= -.2)
    first = stop[0] if len(stop) else 60
    tp = {f'+{t:.0%}': float((h[:first] >= t).any()) for t in (.1, .2, .3)}
    hold = px[i + 60] / px[i] - 1
    # take-profit exit: first +20% target hit before the stop, else stop at -20%, else hold to day 60
    hit = np.flatnonzero(h[:first] >= .2)
    exit_tp = .2 if len(hit) else (-.2 if len(stop) else hold)
    return {'ex60': hold - (s[i + 60] / s[i] - 1), 'hold60': hold, 'tp20': exit_tp, 'max60': h.max(), **tp}


def run(ev):
    rows = []
    for _, e in ev.iterrows():
        b = data.bars(e['ticker'], start='2004-01-01')
        px, hi, lo = b['adj_close'].values, b['adj_high'].values, b['adj_low'].values
        s = spy.reindex(b.index).ffill().values
        i0 = b.index.searchsorted(pd.Timestamp(e['week']))   # Monday of the spike week (or next session)
        if i0 >= len(b) or b.index[i0] > pd.Timestamp(e['week']) + pd.Timedelta(days=7) or g['broken'](b['adj_close'], i0 - 5, i0 + 80):   # no prices yet / reused symbol / bad print
            continue
        for o in OFFSETS:
            r = stats(px, hi, lo, s, i0 + o)
            if r:
                rows.append({'offset': o, **r})
    d = pd.DataFrame(rows).groupby('offset')
    return pd.DataFrame({'n': d.size(), '60d vs SPY med %': d['ex60'].median() * 100, '60d vs SPY mean %': d['ex60'].mean() * 100,
                         'beat SPY %': d['ex60'].apply(lambda x: (x > 0).mean() * 100),
                         'hold 60d mean %': d['hold60'].mean() * 100, 'TP +20%/stop -20% mean %': d['tp20'].mean() * 100,
                         'best high med %': d['max60'].median() * 100,
                         **{f'{k} before -20% %': d[k].mean() * 100 for k in ('+10%', '+20%', '+30%')}}).round(1)


pd.set_option('display.width', 250)
for name, ev in [('breakout (>=2500%)', R[R['growth'] >= 2500]),
                 ('breakout, GOOGL removed', R[(R['growth'] >= 2500) & (R['ticker'] != 'GOOGL')]),
                 ('all spikes', R)]:
    print(f'\n{name}: {len(ev)} events; offset = trading days from the spike week Monday (5 = next Monday)')
    print(run(ev).to_string())
