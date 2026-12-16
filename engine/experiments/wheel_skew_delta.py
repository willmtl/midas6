"""Does the size of the ATM put - call IV gap (close surface, wheel_overlay_grid.IVS.atm) say which delta to sell?
1) The held-no-call extra 7-day put x2 (wheel_gated_put_check.path, marked daily, bought back at ask, loan interest), gated
   on gap > 0, with the delta set by the gap's tercile on gate days (bigger gap -> higher delta, and the reverse) vs fixed
   0.10/0.20/0.30. 2) Every-session 7-day puts (0.10/0.20/0.30) and calls (0.20/0.50) held to expiry, mean P&L in % of spot
   and win rate by gap quintile: the wheel's own put and call legs, and whether call-rich days favour selling calls."""
import numpy as np
import pandas as pd
from engine.experiments.wheel_gated_put_check import path, gate, IVS, S, sess, edge, fs, IS, OOS
from engine.experiments.wheel_overlay_grid import cached, trades

g = IVS.atm
gp = g.where(g > 0)    # tercile cut-offs from gate days up to each day only (no look-ahead)
q1, q2 = gp.expanding(20).quantile(1 / 3).ffill(), gp.expanding(20).quantile(2 / 3).ffill()
for name, f in (('fixed 0.10', 0.10), ('fixed 0.20', 0.20), ('fixed 0.30', 0.30),
                ('bigger gap higher delta 0.15/0.20/0.30', lambda d: 0.20 if not q1[d] < q2[d] else 0.15 if g[d] < q1[d] else 0.20 if g[d] < q2[d] else 0.30),
                ('bigger gap lower delta 0.30/0.20/0.15', lambda d: 0.20 if not q1[d] < q2[d] else 0.30 if g[d] < q1[d] else 0.20 if g[d] < q2[d] else 0.15)):
    v, _ = path(gate(0), delta=f)
    print(f"held no call, gap > 0, x2, {name}: {fs(v)} edge {edge(v, 'all'):+.2f} IS {edge(v[IS], 'is'):+.2f} OOS {edge(v[OOS], 'oos'):+.2f}", flush=True)

qb = pd.qcut(g, 5, labels=False)
print(f"\nATM gap quintile edges (vol pts): {', '.join(f'{x * 100:+.2f}' for x in g.quantile([.2, .4, .6, .8]))}")
for right, dl in (('P', 0.10), ('P', 0.20), ('P', 0.30), ('C', 0.20), ('C', 0.50)):
    tr = cached(f"tr every {right}{dl}", lambda: trades([(right, dl, -1)], 7))
    p = pd.Series({d: v[1] / S[d] * 100 for d, v in tr.items()})
    row = "  ".join(f"Q{b + 1} {p[qb.reindex(p.index) == b].mean():+.3f}% win {(p[qb.reindex(p.index) == b] > 0).mean():.0%}" for b in range(5))
    print(f"  sell {right} {dl:.2f} 7d: {row}", flush=True)
