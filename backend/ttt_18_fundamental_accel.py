"""Item 18, fundamental acceleration vs growth level. Month-end sampling 2020+, live PIT top 500. For each name the latest
quarterly report with avail_date <= month-end (avail_date = period_end + 45 days, so only published results; reports older
than 200 days dropped). Level = revenue YoY growth of that quarter; acceleration = YoY growth minus the prior quarter's YoY
growth. Monthly quintile sorts; Q5 - Q1 of 21- and 63-session excess vs EW (entry next close). Also acceleration within the
top growth tercile, and acceleration among fresh reports (published within the last month). 63-session months overlap."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
F = C.fundamentals()
L = C.asof(F, P, ["rev_yoy", "rev_acc"], C.month_ends(P))
L["rev_yoy"] = L.rev_yoy.clip(-1, 3); L["rev_acc"] = L.rev_acc.clip(-1, 1)
ev = C.forward(P, L, horizons=(21, 63))
ev = ev[ev.x21.notna()]
rows, qt = [], {}
for key in ["rev_yoy", "rev_acc"]:
    for col in ["x21", "x63"]:
        m = C.qspread(ev, key, col); qt[(key, col)] = m
        rows.append(C.spread_row(18, f"{key} Q5-Q1 {col}", m))
hg = ev[ev.groupby("d").rev_yoy.transform(lambda s: s >= s.quantile(2 / 3))]
for col in ["x21", "x63"]:
    rows.append(C.spread_row(18, f"rev_acc Q5-Q1 within top growth tercile {col}", C.qspread(hg, "rev_acc", col, 3), 3, 1))
fr = ev[(ev.d - ev.avail_date).dt.days <= 31]
for col in ["x21", "x63"]:
    rows.append(C.spread_row(18, f"rev_acc Q5-Q1 fresh reports {col}", C.qspread(fr, "rev_acc", col, 3), 3, 1))
R = C.judge(rows)
qm = "\n\n".join(f"{k}: mean monthly {c} by quintile (IS | OOS)\n" + pd.DataFrame({"IS": m[C.IS[0]:C.IS[1]].mean(), "OOS": m[C.OOS[0]:].mean()}).round(2).T.to_string()
                 for (k, c), m in qt.items())
# books: top quintile of acceleration vs top quintile of level, monthly rebalanced, 21-session hold
def top(key):
    e = ev.dropna(subset=[key]); return e[e.groupby("d")[key].transform(lambda s: s >= s.quantile(.8))]
body = (f"Name-months: {len(ev)}, months {ev.d.nunique()}.\n\n## Tests\n\n```\n" + R.round(3).to_string() + "\n```\n\n## Quintile means\n\n```\n" + qm +
        "\n```\n\n## Tails of 21-session excess, top quintile\n\n```\n" + C.tails_table({"top accel": top("rev_acc"), "top growth": top("rev_yoy")}, "x21") +
        "\n```\n\n## Books (top quintile, monthly, 21-session hold)\n\n" + C.book_table(P, {"top accel": top("rev_acc"), "top growth": top("rev_yoy")}, 21) + "\n")
C.write("ttt_18_fundamental_accel", __doc__, body)
