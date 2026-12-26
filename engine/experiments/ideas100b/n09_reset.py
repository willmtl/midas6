"""New idea 9 (engine/reports/new_ideas_2026-12-26.md): bull call delta reset, 2026-12-26.
Base: bull call 0.50/0.25 delta ~30 DTE (_bc.py: Fridays, QQQ above its 50-day mean, 5% of equity debit, held to expiry).
Variant: on any day (15:50) the long leg's Black-Scholes delta is 0.80 or more with 5+ days to expiry, close both legs
(long at the bid, short at the ask) and reopen 0.50/0.25 in the same expiry with the same dollar debit as the original
position; the rest of the gain stays in cash. Also a 0.90 trigger. Ungated runs as a check."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _bc import *

RESETS = []
def reset(th):
    def f(B, d, pos):
        if (pos['e'] - d).days < 5: return pos
        q = quote(QC, d, pos['e'], pos['KL'], 'C')
        if q is None or not (q.delta >= th): return pos
        budget = pos['q'] * pos['deb']
        B.close_all(d)
        p = open_spread(B, d, pos['e'], .50, .25, budget)
        RESETS.append((th, d, p is not None))
        if p is None: return None
        p['deb0'] = pos.get('deb0', pos['deb']); return p
    return f

say(f'QQQ 15:50 call chain days: {len(DAYS)} ({DAYS[0].date()} .. {DAYS[-1].date()})')
for gated in (True, False):
    tag = 'gated' if gated else 'ungated'
    b = run(bull(), gated=gated)[0]; show(f'base: hold bull call 0.50/0.25 ({tag})', b)
    for th in (.80, .90):
        n0 = len(RESETS)
        v = run(bull(), reset(th), gated=gated)[0]
        show(f'reset at long delta {th:.2f} ({tag})', v, f' | resets {len(RESETS) - n0}')
        if gated and th == .80:
            gapups(b, 'base hold'); gapups(v, 'reset 0.80')
            d = (v - b).dropna()
            say(f'  reset minus hold, weekly: weeks differing {(d.abs() > 1e-9).sum()}, sum {d.sum()*100:.1f}%, '
                f'best {d.max()*100:.2f}% worst {d.min()*100:.2f}%')
save('ideas100b_09_reset', 'New idea 9: bull call delta reset (2026-12-26)', 'VERDICT')
