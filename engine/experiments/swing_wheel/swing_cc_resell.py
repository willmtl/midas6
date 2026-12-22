# Early buyback + re-sale: the rule's candidates (0.20, bid >= 0.8%, RSI > 78; earnings skipped) in time order; a call
# is open until bought back early (stock up >= X from the sale spot while the ask < the sale bid, 5m quotes) or until
# its expiry / the trade's exit day; the next candidate after that sells again. No trigger: the rule's schedule.
# Output: engine/reports/swing_cc_resell.txt
import pandas as pd
import engine.experiments.swing_wheel.swing_cc_intraday as I
from engine.experiments.swing_wheel.swing_cc_intraday import G, combined, NY
from engine.experiments.swing_wheel.swing_cc_assign import FR, base, oos
from engine.experiments.swing_wheel.swing_cc_spread import short_leg
from engine.experiments.swing_wheel.swing_cc_defend import path
I.ALL = I.FETCH = True
C = {i: combined(G.loc[i], f, dc, en, prem=.008) for i, (f, dc, en) in FR.items()}
PT = {}
def go(lbl, X):
    r, n = base.copy(), pd.Series(0, index=base.index)
    for i, cs in C.items():
        x, en, free = G.loc[i], FR[i][2], None
        for z in cs:
            if free is not None and z[0] <= free: continue
            if (i, z[0]) not in PT: PT[i, z[0]] = path(x, z)
            s0 = z[6] / (1 + z[4])
            ex = None if X is None else next(((t, a) for t, s, a in PT[i, z[0]] if s / s0 - 1 >= X and 0 < a < z[7]), None)
            n[i] += 1
            if ex: r[i] += (z[7] - ex[1]) / en; free = ex[0]
            else: r[i] += short_leg(x, z, en); free = max(z[0].normalize() + pd.Timedelta(days=2), pd.Timestamp(min(z[5], x.d_out)).tz_localize(NY) + pd.Timedelta('16h'))
    h = lambda m: f"calls {n[m].sum():3d} sum {(r[m] - base[m]).sum() * 100:+6.1f} worst change {(r[m] - base[m]).min() * 100:+5.1f}"
    print(f"{lbl:40s} IS {h(~oos)} | OOS {h(oos)}", flush=True)
go('hold (one call until expiry)', None)
for X in (.01, .02, .03, .04): go(f'buy back at stock +{X:.0%}, then re-sell', X)
