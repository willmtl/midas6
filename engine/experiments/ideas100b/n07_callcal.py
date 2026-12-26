"""New idea 7 (engine/reports/new_ideas_2026-12-26.md): long call calendar as the bull leg, 2026-12-26.
Base: bull call 0.50/0.25 delta ~30 DTE (see _bc.py), opened on Fridays while QQQ is above its 50-day mean, 5% of equity
debit, held to expiry. Variant: on a Friday with the gate on and no position, buy the 0.35-delta call in the expiry
nearest 35 DTE (28-45) for 5% of equity and sell the same-strike call in the expiry nearest 7 DTE (5-9); every Friday
after the short expires sell a new 7-DTE call at that strike; close everything (long at the bid) on a Friday when the
gate is off or 9 days or less remain on the long. Fills: buy ask / sell bid; shorts settle at intrinsic."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _bc import *

def sell_short(B, d, pos):
    e1 = nearest_exp(QC[d], d, 7, 5, 9)
    if e1 is None or e1 >= pos['e']: return
    q = quote(QC, d, e1, pos['K'], 'C')
    if q is None or q.bid <= 0.01: return
    B.trade(d, e1, pos['K'], 'C', -pos['q'], q); pos['ns'] += 1; pos['cred'] += q.bid

def cal_entry(B, d, eq):
    g = QC[d]; e2 = nearest_exp(g, d, 35, 28, 45)
    if e2 is None: return None
    L = by_delta(g, e2, 'C', .35, .01)
    if L is None: return None
    q = .05 * eq / L.ask
    B.trade(d, e2, L.name, 'C', q, L)
    pos = dict(e=e2, K=L.name, q=q, ns=0, cred=0.0, cost=L.ask); sell_short(B, d, pos)
    STATS.append(pos); return pos

def cal_daily(B, d, pos):
    if d.weekday() != 4: return pos
    if (GATED and not gate_on(d)) or (pos['e'] - d).days <= 9:
        B.close_all(d); return None
    if not any(L[3] < 0 for L in B.legs): sell_short(B, d, pos)
    return pos

STATS = []; GATED = True
say(f'QQQ 15:50 call chain days: {len(DAYS)} ({DAYS[0].date()} .. {DAYS[-1].date()}); gate on {GATE[DAYS[0]:].mean()*100:.0f}% of days')
b, nb, mb = run(bull())
show('base: bull call 0.50/0.25 ~30 DTE, gated', b, f' | positions {nb}')
c, nc, mc = run(cal_entry, cal_daily)
show('call calendar 0.35d, 7/35 DTE, gated', c, f' | positions {nc}')
say(f'  quotes missing (intrinsic used): base {mb}, calendar {mc}; calendar shorts per position median '
    f'{np.median([p["ns"] for p in STATS]):.0f}, short credits / long cost median {np.median([p["cred"] / p["cost"] for p in STATS]) * 100:.1f}%')
gapups(b, 'base bull call'); gapups(c, 'call calendar')
both = pd.concat([b, c], axis=1, keys=['b', 'c']).fillna(0)
say(f'  weekly correlation calendar vs bull call: {both.b.corr(both.c):.2f}')
# sleeves on top of the stack, 1x each
SW = stack_weekly(both.index).fillna(0)
show('stack + bull call', SW + both.b)
show('stack + call calendar', SW + both.c)
# ungated check
GATED = False
b2, _, _ = run(bull(), gated=False); show('base bull call, ungated', b2)
c2, _, _ = run(cal_entry, cal_daily, gated=False); show('call calendar, ungated', c2)
save('ideas100b_07_callcal', 'New idea 7: long call calendar as the bull leg (2026-12-26)', 'VERDICT')
