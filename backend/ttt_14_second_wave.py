"""Item 14, second-wave momentum. Breakout day: a live top-500 name closes above its prior 252-session high (max of highs
over d-252..d-1). A = first breakout: no breakout in the prior 252 sessions. B = second breakout: an earlier breakout 21-126
sessions ago, none in the last 20 sessions (consolidation), and a pullback of at least 8% (min close of the last 20 sessions
<= 0.92 x max close of the last 126). Both judged at the breakout close, entry next close. Primary 21-session excess vs EW,
B minus A. Also each group's level vs EW and 5/63 sessions."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
c, hi, live = P["close"], P["high"], P["live"]
brk = (c > hi.rolling(252, min_periods=240).max().shift(1)) & live
bf = brk.astype(float)
first = brk & (bf.shift(1).rolling(252, min_periods=240).sum() == 0)
second = brk & (bf.shift(21).rolling(106).sum() > 0) & (bf.shift(1).rolling(20).sum() == 0) & \
    (c.shift(1).rolling(20).min() <= .92 * c.shift(1).rolling(126).max())
def evs(m):
    e = m.stack(); e = e[e].reset_index(); e.columns = ["d", "t", "x"]
    e = C.forward(P, e[["t", "d"]][e.d >= C.IS[0]])
    return e[e.x63.notna()]
A, B = evs(first), evs(second)
rows = C.comp_rows(14, "B second - A first", B, A, ["x5", "x21", "x63"]) + C.level_rows(14, "A first level", A, ["x21"]) + \
    C.level_rows(14, "B second level", B, ["x21"])
R = C.judge(rows)
body = (f"Events: first breakouts {len(A)}, second breakouts {len(B)}.\n\n## Tests (excess %, monthly-clustered t)\n\n```\n" +
        R.round(3).to_string() + "\n```\n\n## Tails of 21-session excess\n\n```\n" + C.tails_table({"A first": A, "B second": B}, "x21") +
        "\n```\n\n## Event books (21-session hold)\n\n" + C.book_table(P, {"A first": A, "B second": B}, 21) + "\n")
C.write("ttt_14_second_wave", __doc__, body)
