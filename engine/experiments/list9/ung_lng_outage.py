# UNG after public LNG export outage / restart notices (List 9 #4). No machine-readable outage feed (FERC/DOE notices,
# operator press releases): dates hand-listed from public reporting (verify before reuse). One event per outage.
# Announcement-day UNG move, then forward 5/21 sessions from the next open; control: all other UNG days with a same-sign
# move at least as large (|move| >= 0.8 x the event's move), one per 21 sessions. Output: engine/reports/ung_lng_outage.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.list9.ev import tails
EV = [('2020-08-27', 'out', 'Hurricane Laura: Cameron, Sabine Pass shut'),
      ('2022-06-14', 'out', 'Freeport: out until late 2022 (fire 06-08)'),
      ('2024-01-16', 'out', 'Freeport: trains tripped in freeze'),
      ('2024-07-08', 'out', 'Hurricane Beryl: Freeport shut'),
      ('2020-10-13', 'restart', 'Cameron restart after Laura/Delta'),
      ('2023-01-26', 'restart', 'FERC approves Freeport partial restart'),
      ('2023-02-21', 'restart', 'Freeport first cargo / train restart confirmed'),
      ('2024-07-19', 'restart', 'Freeport restarts after Beryl')]
b = D.bars('UNG', start='2019-01-01')
for _, s in D.splits('UNG').iterrows():   # the 2024-01 1:4 reverse split is not in the bars: adjust where the jump shows
    k = b.index.searchsorted(pd.Timestamp(s.execution_date))
    if 0 < k < len(b) and abs(b.open.iloc[k] / b.close.iloc[k - 1] - 1) > .3: b.iloc[:k] *= s.split_from / s.split_to
c = b.close; r = c.pct_change()
def fw(i, h): return c.iloc[i + h] / b.open.iloc[i + 1] - 1 if i + h < len(b) else np.nan
out, used = ['UNG raw returns (no SPY adjustment; gas is not an equity beta)'], set()
for d, kind, what in EV:
    i = b.index.searchsorted(pd.Timestamp(d)); used |= set(range(i - 21, i + 22))
    out.append(f'{d} {kind:7s} day {r.iloc[i]:+6.1%} | next 5d {fw(i, 5):+6.1%} 21d {fw(i, 21):+6.1%} | {what}')
for kind in ('out', 'restart'):
    ev = [b.index.searchsorted(pd.Timestamp(d)) for d, k, _ in EV if k == kind]
    for h in (5, 21):
        v = pd.Series([fw(i, h) for i in ev]); out.append(f'{kind:7s} {h:2d}d ' + tails(v, ''))
# control: same-size days, same sign as the expected move (outage -> gas down, restart -> gas up)
for kind, sgn in (('out', -1), ('restart', 1)):
    mv = np.median([abs(r.iloc[b.index.searchsorted(pd.Timestamp(d))]) for d, k, _ in EV if k == kind])
    ix, last = [], -99
    for i in np.where((sgn * r >= 0.8 * mv).values)[0]:
        if i not in used and i - last > 21: ix.append(i); last = i
    for h in (5, 21):
        out.append(f'control {kind} (|move| >= {0.8 * mv:.1%}) {h:2d}d ' + tails(pd.Series([fw(i, h) for i in ix]), ''))
print('\n'.join(out)); open('engine/reports/ung_lng_outage.txt', 'w').write('\n'.join(out) + '\n')
