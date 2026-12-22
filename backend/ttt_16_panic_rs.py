"""Item 16, relative strength during panic. Selloff episode: SPY 5-session return <= -4% (first such close per 21 sessions).
At the episode close d: A = live top-500 names with a positive 5-session return (held up), B = all other live names.
A2 = names positive through this AND the previous episode (consecutive selloffs, previous within 126 sessions).
Entry next close; 21/63-session excess vs EW. Episodes are few, so the paired t is per month = per episode."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
c, live = P["cf"], P["live"]
spy5 = P["close"]["SPY"] / P["close"]["SPY"].shift(5) - 1
r5 = c / c.shift(5) - 1
eps, last = [], -999
for k, (d, x) in enumerate(spy5.items()):
    if x <= -.04 and k - last >= 21 and d >= pd.Timestamp("2019-06-01"):
        eps.append(d); last = k
rowsA, rowsB, rowsA2, prevpos = [], [], [], set()
prevd = None
for d in eps:
    lv = live.loc[d]; names = lv[lv].index; rr = r5.loc[d, names].dropna()
    pos = set(rr[rr > 0].index)
    rowsA += [(t, d) for t in pos]; rowsB += [(t, d) for t in rr.index if t not in pos]
    if prevd is not None and c.index.get_loc(d) - c.index.get_loc(prevd) <= 126:
        rowsA2 += [(t, d) for t in pos & prevpos]
    prevpos, prevd = pos, d
mk = lambda r: C.forward(P, pd.DataFrame(r, columns=["t", "d"]))
A, B, A2 = mk(rowsA), mk(rowsB), mk(rowsA2)
A, B, A2 = [x[(x.d >= C.IS[0]) & x.x63.notna()] for x in (A, B, A2)]
ep = [d.date() for d in eps if d >= pd.Timestamp(C.IS[0])]
rows = C.comp_rows(16, "A held up - B rest", A, B, ["x21", "x63"]) + C.comp_rows(16, "A2 twice - B rest", A2, B, ["x21", "x63"])
R = C.judge(rows)
per = pd.DataFrame({"A": A.groupby("d").x21.mean(), "B": B.groupby("d").x21.mean(), "nA": A.groupby("d").size(),
                    "A2": A2.groupby("d").x21.mean()}).round(2)
body = (f"Episodes 2020+: {len(ep)}: {ep}\n\nEvents: A {len(A)}, B {len(B)}, A2 {len(A2)}.\n\n## Tests\n\n```\n" + R.round(3).to_string() +
        "\n```\n\n## Per episode mean 21-session excess\n\n```\n" + per.to_string() + "\n```\n\n## Tails of 21-session excess\n\n```\n" +
        C.tails_table({"A": A, "B": B, "A2": A2}, "x21") + "\n```\n\n## Event books (21-session hold)\n\n" +
        C.book_table(P, {"A held up": A, "B rest": B}, 21) + "\n")
C.write("ttt_16_panic_rs", __doc__, body)
