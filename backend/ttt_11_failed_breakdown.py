"""Item 11, failed breakdown recovery. Breakdown day b: a live top-500 name closes below its prior 252-session low (min of
lows over b-252..b-1; first breakdown per name per 21 sessions). Decision at the close of b+3 for BOTH groups: A = close at
b+3 back at or above the broken level (reclaimed within three sessions), B = still below. Entry at the close of b+4.
Primary: 21-session excess vs the equal-weight live universe, A minus B (monthly paired). Also 5 and 63 sessions."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
c, lo, live = P["close"], P["low"], P["live"]
lvl = lo.rolling(252, min_periods=240).min().shift(1)
brk = (c < lvl) & live
ev = brk.stack(); ev = ev[ev].reset_index(); ev.columns = ["d", "t", "x"]
ev = ev[ev.d >= "2019-12-01"]
ev = C.forward(P, ev[["t", "d"]], horizons=())
ev = C.first_per(ev, 21)
idx = c.index; col = {t: k for k, t in enumerate(c.columns)}
cv, lv = c.ffill().values, lvl.values
i3 = ev.i.values + 3
ok = i3 < len(idx)
ev = ev[ok].copy(); i3 = i3[ok]
ci = ev.t.map(col).values
ev["reclaim"] = cv[i3, ci] >= lv[ev.i.values, ci]
ev["d"] = idx[i3]                                   # decision date = b+3 for both groups
ev = C.forward(P, ev[["t", "d", "reclaim"]])
ev = ev[(ev.d >= C.IS[0]) & ev.x63.notna()]
A, B = ev[ev.reclaim], ev[~ev.reclaim]
rows = C.comp_rows(11, "A reclaim - B below", A, B, ["x5", "x21", "x63"]) + C.level_rows(11, "A reclaim level", A, ["x21"]) \
    + C.level_rows(11, "B below level", B, ["x21"])
R = C.judge(rows)
body = (f"Events: {len(ev)} breakdowns, A reclaimed {len(A)} ({100*len(A)/len(ev):.0f}%), B stayed below {len(B)}.\n\n"
        "## Tests (excess %, monthly-clustered t; d = mean difference or level)\n\n```\n" + R.round(3).to_string() + "\n```\n\n"
        "## Tails of 21-session excess per event\n\n```\n" + C.tails_table({"A": A, "B": B}, "x21") + "\n```\n\n"
        "## Event books (equal weight, 21-session hold)\n\n" + C.book_table(P, {"A reclaim": A, "B below": B}, 21) + "\n")
C.write("ttt_11_failed_breakdown", __doc__, body)
