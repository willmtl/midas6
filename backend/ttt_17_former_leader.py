"""Item 17, former leader resurrection. Month-end sampling. Prolonged underperformance: the live top-500 name's 252-session
return trails the EW universe by >= 20 points. Rebound: 21-session return >= +10% and close above its 50-session SMA.
A = rebounding former leaders: top-quintile 12-1 momentum among live names 252 sessions earlier. B = other rebounds with
the same underperformance. Decision at month-end close, entry next close; 21/63-session excess vs EW, A minus B."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
c, live, ewi = P["cf"], P["live"], P["ewi"]
mom = (c.shift(21) / c.shift(252) - 1).where(live)
leader = (mom.rank(axis=1, pct=True) >= .8).shift(252)
under = (c / c.shift(252) - 1).sub(ewi / ewi.shift(252) - 1, axis=0) <= -.20
reb = (c / c.shift(21) - 1 >= .10) & (c > c.rolling(50).mean())
me = c.index.to_series().groupby(c.index.to_period("M")).max().values
sig = (under & reb & live).loc[me]
lead = leader.loc[me].fillna(False).astype(bool)
def evs(m):
    e = m.stack(); e = e[e].reset_index(); e.columns = ["d", "t", "x"]
    e = C.forward(P, e[["t", "d"]][e.d >= C.IS[0]])
    return e[e.x63.notna()]
A, B = evs(sig & lead), evs(sig & ~lead)
rows = C.comp_rows(17, "A former leader - B other", A, B, ["x21", "x63"]) + C.level_rows(17, "A level", A, ["x21", "x63"]) + \
    C.level_rows(17, "B level", B, ["x21", "x63"])
R = C.judge(rows)
body = (f"Events: A {len(A)}, B {len(B)}.\n\n## Tests\n\n```\n" + R.round(3).to_string() + "\n```\n\n## Tails of 63-session excess\n\n```\n" +
        C.tails_table({"A": A, "B": B}, "x63") + "\n```\n\n## Event books (63-session hold)\n\n" + C.book_table(P, {"A former leader": A, "B other": B}, 63) + "\n")
C.write("ttt_17_former_leader", __doc__, body)
