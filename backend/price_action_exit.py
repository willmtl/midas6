"""Price-action exits on the no-hindsight mix (PIT 100 playbook, PIT top 10/20 book, N=10, 2018+), on top of +20% target / 21d hold:
trailing stop from the best close, exit on a close under the prior 2-day low once up, first red day after a gain. Entry at the day-1 open
(base) or the day-1 close (price_action2.py). Trade tails + top-10-trade share of P&L, so a gain isn't a few lucky wins."""
import numpy as np, pandas as pd
from price_action2 import B, per, play, BARS, cell
from swing_portfolio import sim


def trade(t, e, j, rule):
    b = BARS[t]; o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close")); s = b.index.get_loc(e)
    if s + j + 21 >= len(b):
        return None
    E = o[s] if j < 0 else c[s + j]; a = s if j < 0 else s + j + 1   # first day held overnight-to-close
    best = E
    for n in range(a, a + 21):                                      # 21 held days for both entry timings
        if h[n] >= E * 1.2 and n > (s + j if j >= 0 else s - 1):
            return n, max(.2, o[n] / E - 1) if o[n] >= E * 1.2 else .2, E
        best = max(best, c[n])
        if rule(c, l, n, E, best):
            return n, c[n] / E - 1, E
    return n, c[n] / E - 1, E


R = {"none (base)": lambda c, l, n, E, best: False,
     "trail 8% from best close": lambda c, l, n, E, best: c[n] < best * .92,
     "trail 12% from best close": lambda c, l, n, E, best: c[n] < best * .88,
     "trail 8% once up 10%": lambda c, l, n, E, best: best >= E * 1.1 and c[n] < best * .92,
     "close < prior 2d low once up 5%": lambda c, l, n, E, best: best >= E * 1.05 and c[n] < min(l[n - 1], l[n - 2]),
     "first red close once up 10%": lambda c, l, n, E, best: best >= E * 1.1 and c[n] < c[n - 1],
     "breakeven once up 10%": lambda c, l, n, E, best: best >= E * 1.1 and c[n] < E}
if __name__ == "__main__":
    for j, lab0 in ((-1, "day-1 open"), (0, "day-1 close")):
        for lab, rule in R.items():
            tr = []
            for e, x, rk, t, r, _ in play:
                q = trade(t, e, j, rule)
                if q:
                    b = BARS[t]; n, r2, E = q; a = b.index.get_loc(e) + (j + 1 if j >= 0 else 0)   # close entry: first held day is the next session (park sold at the entry close)
                    tr.append((b.index[a], b.index[n], rk, t, r2, pd.Series(b.Close.values[a:n + 1] / E, b.index[a:n + 1])))
            tr.sort(key=lambda q: q[0])
            rr = pd.DataFrame({"r": [q[4] for q in tr], "y": [q[0].year for q in tr]})
            s = " ".join(f"{cell(rr[(rr.y >= a) & (rr.y <= z)]):14}" for a, z in ((2017, 2019), (2020, 2023), (2024, 9999)))
            top = rr.r.nlargest(10).sum() / rr.r.sum()
            for N, mb in B.items():
                eq = sim(tr, 10, .002, mb.index.to_series(), mb, True)[3].pct_change().fillna(0)
                print(f"{lab0:11} {lab:32} {s + f' top10 {100 * top:3.0f}%' if N == 10 else '':57} PIT{N}: {per(eq)}")
