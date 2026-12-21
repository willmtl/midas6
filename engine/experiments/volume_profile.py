"""Market Profile / volume profile rules (Dalton, "Mind Over Markets"; Steidlmayer) on QQQ and SPY 5-minute bars 2017-2026.
Prior-session volume profile: each 5-min bar's volume at its typical price (h+l+c)/3 in 0.05% bins; POC = the busiest
bin, value area (VAL..VAH) = 70% of volume grown outward from the POC.
1. 80% rule: the session opens outside yesterday's value area, then two consecutive 30-min closes are back inside it:
   enter at that close toward the far edge; exit at the far edge (target), back outside the near edge (stop, on a
   5-min close) or the session close.
2. Open outside the value area and no re-entry by 10:30: follow the open's side from 10:30 to the close (initiative).
   (A first version skipped days that re-entered later in the session: look-ahead, +12 bp; honest version below.)
3. POC magnet: at 10:00, price above / below yesterday's POC: fade toward it until it is touched or the close.
4. Overnight: yesterday's close above / below its own POC, close to next open.
Net 2 bp a round trip. Mean bps, t, n [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/volume_profile.py"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data

COST = 2e-4


def load(tk, d):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    return (d, b) if len(b) >= 70 and b.volume.sum() > 0 else None


def profile(b):
    tp = (b.high + b.low + b.close) / 3
    w = tp.iloc[0] * 5e-4
    vol = b.volume.groupby(np.floor(tp / w)).sum().sort_index()
    i = lo = hi = vol.values.argmax()
    tot, acc = vol.sum(), vol.iloc[i]
    while acc < .7 * tot:   # add the bigger neighbour each step
        up = vol.iloc[hi + 1] if hi + 1 < len(vol) else -1
        dn = vol.iloc[lo - 1] if lo > 0 else -1
        if up >= dn:
            hi += 1; acc += up
        else:
            lo -= 1; acc += dn
    return vol.index[i] * w + w / 2, vol.index[lo] * w, (vol.index[hi] + 1) * w


def show(x):
    x = pd.Series(x, dtype=float).dropna()
    if len(x) < 10:
        return f"n {len(x):4d}"
    return f"{x.mean() * 1e4:+6.1f}bp t {x.mean() / x.std() * np.sqrt(len(x)):+5.1f} n {len(x):4d}"


def line(k, s):
    s = pd.Series(s, dtype=float).dropna()
    print(f"  {k:46s} {show(s)} | {show(s[:'2021'])} | {show(s['2022':])}")


for tk in ('QQQ', 'SPY'):
    days = data.bars(tk, '2017-01-01').index
    with ThreadPoolExecutor(8) as ex:
        B = dict(x for x in ex.map(lambda d: load(tk, d), days) if x)
    ds = sorted(B)
    dv = data.dividends(tk)   # raw 5-min prices: add the cash dividend back on ex-dates so ex-div opens are not fake gaps
    DV = pd.Series(dv.cash_amount.values, pd.to_datetime(dv.ex_dividend_date)).groupby(level=0).sum() if len(dv) else pd.Series(dtype=float)
    R = {k: {} for k in ('r80', 'r80_long', 'r80_short', 'init', 'poc', 'ovn_above', 'ovn_below', 'gap', 'init_long', 'init_short')}
    for y, d in zip(ds, ds[1:]):
        poc, val, vah = profile(B[y])
        b = B[d]; hm = b.index.strftime('%H:%M'); c = pd.Series(b.close.values, hm)
        o, last = b.open.iloc[0], c.iloc[-1]
        pc = B[y].close.iloc[-1] - DV.get(pd.Timestamp(d), 0.0)   # ex-dividend prior close
        (R["ovn_above"] if B[y].close.iloc[-1] > poc else R["ovn_below"])[d] = o / pc - 1 - COST
        if '10:25' in c.index and o != pc:   # control: gap not filled by 10:30, follow the gap side
            g = 1 if o > pc else -1
            if ((c[:'10:25'] - pc) * g > 0).all():
                R['gap'][d] = g * (last / c['10:25'] - 1) - COST
        px10 = b.open.iloc[6]
        side = np.sign(poc - px10)   # fade toward the POC
        after = c.iloc[6:]
        hit = after[(after - poc) * side >= 0]
        R['poc'][d] = side * ((hit.iloc[0] if len(hit) else last) / px10 - 1) - COST
        if val <= o <= vah:
            continue
        up = o > vah   # opened above: re-entry trades down to VAL
        c30 = c[[t for t in c.index if t[3:] in ('25', '55')]]   # 30-min closes (bars ending :30 / :00)
        inside = (c30 >= val) & (c30 <= vah)
        two = inside & inside.shift(fill_value=False)
        if two.any():
            t0 = two.idxmax(); e = c[t0]; path = c[c.index > t0]
            tgt, stop = (val, vah) if up else (vah, val)
            s = -1 if up else 1
            ex_ = path[((path - tgt) * s >= 0) | ((path - stop) * s < 0)]
            r = s * ((ex_.iloc[0] if len(ex_) else last) / e - 1) - COST
            R['r80'][d] = r; R['r80_short' if up else 'r80_long'][d] = r
        if '10:25' in c.index and not ((c[:'10:25'] >= val) & (c[:'10:25'] <= vah)).any():
            R['init'][d] = (1 if up else -1) * (last / c['10:25'] - 1) - COST
            R['init_long' if up else 'init_short'][d] = R['init'][d]
    print(f"{tk}: {len(ds)} days. [all | <=2021 | 2022+], net of 2 bp")
    line('1. 80% rule (re-entry, to far edge)', R['r80'])
    line('   long side (opened below VAL)', R['r80_long'])
    line('   short side (opened above VAH)', R['r80_short'])
    line('2. open outside VA, no re-entry by 10:30: follow', R['init'])
    line('   long (opened above VAH)', R['init_long'])
    line('   short (opened below VAL)', R['init_short'])
    line('   control: gap not filled by 10:30, follow', R['gap'])
    line('3. POC magnet from 10:00', R['poc'])
    line('4. overnight, close above own POC', R['ovn_above'])
    line('   overnight, close below own POC', R['ovn_below'])
