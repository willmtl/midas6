"""Levitation (youtube DHViE1YZ710): SPXW 0DTE, sell an ATM 5-wide credit spread (~2.55 credit) after the open; once
the market moves its way, buy the 5-wide debit spread one strike over (short at the old short) for <= the credit:
a "floating" butterfly that cannot lose, held to the cash settlement. If it just meanders, close it for a small loss.
Simplified: one layer (he stacks more flies / spreads on further moves; not modelled). Entry 09:45 at the strike nearest
spot (multiple of 5). Side: put spread, call spread, or with the 09:35-09:45 move (dir). Not transformed by the time stop
(minutes after entry, or held to the close) or loss stop L pts: closed at the mark (buy at ask, sell at bid).
Transform = limit order: fills when the debit spread's ask <= credit - fees. Fees $0.65 a leg. 5-minute NBBO marks.
Settlement as zerodte_breakeven_ic.py. Book: 1 spread a day on a 5-point (max loss) risk unit, return = P&L / 5.
IS <= 2023 | OOS 2024+. Three horizons: 3d/10d/40d rolling sums of daily P&L."""
import itertools
import os
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.intraday import frame

FEE, W, T0 = .0065, 5, '09:45'
IV, MID = os.environ.get('IV', '5m'), bool(os.environ.get('MID'))  # MID: opening orders (entry, transform) at mid
spy = data.bars('SPY')['close']
days = [d for d in spy.index[spy.index >= '2021-01-01'] if d >= pd.Timestamp('2022-05-16') or d.weekday() in (0, 2, 4)]
CFG = list(itertools.product(('put', 'call', 'dir'), (30, 60, 120, 999), (.5, 1.0, 99)))


def run(g, C, side, tstop, L):
    s0 = g[g.t == T0].S.iloc[0]
    K = 5 * round(s0 / 5)
    r, sgn = ('P', -1) if side == 'P' else ('C', 1)
    lo, hi = K + sgn * W, K - sgn * W  # lo = long leg of the credit spread, hi = new long of the debit spread
    q = {k: g[g.strike == k].set_index('t')[[r + 'b', r + 'a']].set_axis(['b', 'a'], axis=1).loc[T0:] for k in (lo, K, hi)}
    if any(len(v) < 2 for v in q.values()):
        return None
    m = {k: (v.b + v.a) / 2 if MID else None for k, v in q.items()}
    credit = (m[K].iloc[0] - m[lo].iloc[0]) if MID else q[K].b.iloc[0] - q[lo].a.iloc[0]
    if credit <= 0:
        return None
    iv_ = lambda k: max((k - C) if r == 'P' else (C - k), 0)
    t_end = (pd.Timestamp(f'2000-01-01 {T0}') + pd.Timedelta(minutes=tstop)).strftime('%H:%M') if tstop < 999 else '99:99'
    for t in q[K].index[1:]:
        if t not in q[hi].index or t not in q[lo].index:
            continue
        debit = (m[hi][t] - m[K][t]) if MID else q[hi].a[t] - q[K].b[t]
        if debit <= credit - 4 * FEE:  # transformed: butterfly lo/K/hi, settles >= 0
            fly = iv_(lo) - 2 * iv_(K) + iv_(hi)
            return dict(credit=credit, pnl=credit - debit + fly - 4 * FEE, how='fly', fly=fly)
        close = q[K].a[t] - q[lo].b[t]
        if credit - close <= -L or t >= t_end:
            return dict(credit=credit, pnl=credit - close - 4 * FEE, how='stop' if credit - close <= -L else 'time', fly=0)
    return dict(credit=credit, pnl=credit - iv_(K) + iv_(lo) - 2 * FEE, how='hold', fly=0)


rows = []
for d in days:
    try:
        g, b5 = frame('SPXW', d, d, IV), data.bars_5m('SPY', f'{d:%Y-%m-%d}')
    except Exception:
        continue
    if g is None or b5 is None or not len(b5) or not (g.t == '15:55').any() or not (g.t == T0).any() \
            or not (g.t == '09:35').any():
        continue
    C = g[g.t == '15:55'].S.iloc[0] * spy[d] / b5.open.iloc[-1]
    up = g[g.t == T0].S.iloc[0] > g[g.t == '09:35'].S.iloc[0]
    for side, ts, L in CFG:
        s = {'put': 'P', 'call': 'C', 'dir': 'P' if up else 'C'}[side]
        o = run(g, C, s, ts, L)
        if o:
            rows.append(dict(d=d, side=side, ts=ts, L=L, **o))
df = pd.DataFrame(rows)
_dst = f'engine/.cache/levitation_{IV}' + ('_midentry' if MID else '') + '.parquet'
_tmp = str(_dst) + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, _dst)

sh = lambda r: r.mean() / r.std() * np.sqrt(252)
print(f"SPXW Levitation, {IV} marks, mid entries {MID}, {df.d.nunique()} days, entry {T0}, 5-wide ATM")
for (side, ts, L), x in df.groupby(['side', 'ts', 'L']):
    r = x.set_index('d').pnl / W
    hz = ' '.join(f"{h}d {x.pnl.rolling(h).sum().mean():+.2f}" for h in (3, 10, 40))
    print(f"{side:4s} ts {ts:3d} L {L:4.1f}: credit {x.credit.mean():.2f} fly {(x.how == 'fly').mean():.0%} "
          f"pnl {x.pnl.mean():+.3f} (t {x.pnl.mean() / x.pnl.std() * np.sqrt(len(x)):+.1f}) Sharpe {sh(r):+.2f} "
          f"IS {sh(r[r.index.year <= 2023]):+.2f} OOS {sh(r[r.index.year >= 2024]):+.2f} | {hz}")
