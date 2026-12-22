# Early close of the rule's calls (0.20, bid >= 0.8%, buyback): after the sale, on each 5m bar until expiry (or the trade's
# exit day), buy the call back at the ask once the stock is up >= X from the sale spot while the ask is still below the
# sale bid (call still in profit). No trigger: the rule's settlement (swing_cc_spread.short_leg). ThetaData 5m chains of
# every session the call is open (expiry-day chains fetched, serial). Output: engine/reports/swing_cc_defend.txt
import pandas as pd
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_intraday import combined, CAL, NY
from engine.experiments.swing_wheel.swing_cc_assign import G, FR, base, oos
from engine.experiments.swing_wheel.swing_cc_spread import short_leg
def path(x, z):
    """[(5m ts, spot, call ask)] after the sale until 15:50 on min(expiry, trade exit day)."""
    ts, e, k = z[0], z[5], z[6]; d = ts.tz_localize(None).normalize(); last = min(e, x.d_out); out = []
    for dd in CAL[(CAL >= d) & (CAL <= last)]:
        q = D.chain_5m(x.t, str(dd.date()), str(e.date()))
        b = D.bars_5m(x.t, str(dd.date()))
        if q is None or b is None or not len(b): continue
        q = q[(q.right == 'C') & (q.strike == k)].set_index('timestamp').ask
        for t5, s in b.close.items():
            if t5 + pd.Timedelta('5min') <= ts or t5.hour * 60 + t5.minute > 15 * 60 + 50 or t5 not in q.index: continue
            out.append((t5, s, q[t5]))
    return out
P = {}
for i, (f, dc, en) in FR.items():
    x = G.loc[i]
    P[i] = [(z, path(x, z), short_leg(x, z, en)) for z in combined(x, f, dc, en, prem=.008)]
print('paths done', sum(len(v) for v in P.values()), flush=True)
def go(lbl, trig):
    r, n, hit = base.copy(), pd.Series(0, index=base.index), 0
    for i, cs in P.items():
        en = FR[i][2]; n[i] = len(cs)
        for z, pth, keep in cs:
            s0 = z[6] / (1 + z[4]); ex = next((a for _, s, a in pth if trig(s / s0 - 1, (s - s0) / (z[6] - s0)) and 0 < a < z[7]), None)
            hit += ex is not None; r[i] += (z[7] - ex) / en if ex is not None else keep
    h = lambda m: f"calls {n[m].sum():3d} sum {(r[m] - base[m]).sum() * 100:+6.1f} big {(base[m] >= .15).mean() * 100:.0f}%->{(r[m] >= .15).mean() * 100:.0f}% worst change {(r[m] - base[m]).min() * 100:+5.1f}"
    print(f"{lbl:44s} IS {h(~oos)} | OOS {h(oos)} | closed early {hit}", flush=True)
go('rule (hold)', lambda up, frac: False)
for X in (.01, .02, .03, .04): go(f'stock up >= {X:.0%}, call in profit', lambda up, frac, X=X: up >= X)
for F in (.33, .5, .75): go(f'stock {F:.0%} of the way to the strike', lambda up, frac, F=F: frac >= F)
