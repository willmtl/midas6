#!/usr/bin/env python3
"""BUYBACK LONG/SHORT (goal: "explore it until you find a way to trade it").
Long-only shrinker books only track the market (buyback_explore.md); the shrink filter's +2.5%/yr sits inside the universe.
Tradable form tested here: long share-count shrinkers / short share-count diluters (net share issuance spread), dollar neutral.
Same panel and book engine as buyback_book_perfect.py (point-in-time SEC XBRL, formed 3 months after quarter end,
mcap >= $300M, price >= $5, held 3 months, 10 bp a side). Short leg pays BORROW %/yr (flat; 2 and 5 shown).
Grid picked on 2010-2023, judged on 2024+. Run: deck-stack exec backend -- python -u buyback_ls.py"""
import itertools, sys

import numpy as np, pandas as pd

sys.argv = sys.argv[:1]
src = open(__file__.replace("buyback_ls.py", "buyback_book_perfect.py")).read()
exec(src[:src.index("rows, series = [], {}")])  # reuse panel, features, book_months, st, cutq, WIN (stops before its grid)

LONG = {"shrink < -2%": lambda x: x.ns < -.02, "shrink < -4%": lambda x: x.ns < -.04, "ns bottom quintile": lambda x: x.nsr <= .2}
SHORT = {"dilute > +5%": lambda x: x.ns > .05, "dilute > +10%": lambda x: x.ns > .10, "dilute > +20%": lambda x: x.ns > .20,
         "ns top quintile": lambda x: x.nsr > .8, "ns top decile": lambda x: x.nsr > .9}
d["nsr"] = d.groupby("fd").ns.rank(pct=True)


def univ(vc, sc):
    g = d[d.ns.notna()]
    if vc:
        g = cutq(g, "vol", vc, True)
    if sc:
        g = cutq(g, "size", sc, False)
    return g


rows, ser = [], {}
cache = {}
for (vc, sc), (ln, lf), (sn, sf) in itertools.product(((None, None), (.5, None), (None, .5), (None, .33), (.5, .5)),
                                                      LONG.items(), SHORT.items()):
    u = univ(vc, sc)
    kl, ks = (vc, sc, ln), (vc, sc, sn)
    if kl not in cache:
        cache[kl] = book_months(u[lf(u)]).loc["2010-04":]
    if ks not in cache:
        cache[ks] = book_months(u[sf(u)]).loc["2010-04":]
    for bw in (2, 5):
        s = (cache[kl] - cache[ks] - bw / 1200).dropna()
        key = (f"vol {vc}" if vc else "-", f"size {sc}" if sc else "-", ln, sn, bw)
        ser[key] = s
        row = dict(zip(("vol", "size", "long", "short", "borrow"), key),
                   nL=int(u[lf(u)].groupby("fd").size().median()), nS=int(u[sf(u)].groupby("fd").size().median()))
        for wn, (a, b) in WIN.items():
            row[f"{wn} cagr"], row[f"{wn} sh"], row[f"{wn} dd"] = st(cut(s, a, b))
        rows.append(row)
R = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
cols = ["vol", "size", "long", "short", "nL", "nS"] + [f"{w} {k}" for w in WIN for k in ("cagr", "sh", "dd")]
r2 = R[R.borrow == 2]
print(f"cells: {len(r2)} (borrow 2%/yr); top 20 by IS 2010-23 Sharpe:")
print(r2.sort_values("IS 10-23 sh", ascending=False)[cols].head(20).to_string(index=False))
print("\nmedian over all cells:", r2[[c for c in cols if " sh" in c]].median().round(2).to_dict())
print("share of cells with OOS Sharpe > 0:", round((r2["OOS 24+ sh"] > 0).mean(), 2))

best = tuple(r2.sort_values("IS 10-23 sh", ascending=False).iloc[0][["vol", "size", "long", "short", "borrow"]])
spym = MR["SPY"].loc["2010-04":]
for key in (best, best[:4] + (5,)):
    s = ser[key]
    print(f"\n== {key} ==")
    print("  beta to SPY:", round(np.polyfit(spym.reindex(s.index).fillna(0), s, 1)[0], 2),
          "corr:", round(s.corr(spym.reindex(s.index)), 2))
    yr = s.groupby(s.index.year).apply(lambda v: (1 + v).prod() - 1)
    print("  by year %:", (yr * 100).round(1).to_dict())
    for wn, (a, b) in (("IS 10-23", WIN["IS 10-23"]), ("OOS 24+", WIN["OOS 24+"])):
        c = cut(s, a, b)
        print(f"  {wn}: {st(c)} | months win {(c > 0).mean():.0%} | without top 10% months {st(c.drop(c.nlargest(max(1, len(c) // 10)).index))}"
              f" | without bottom 10% {st(c.drop(c.nsmallest(max(1, len(c) // 10)).index))}")
    L, S = cache[(None if key[0] == "-" else float(key[0].split()[1]), None if key[1] == "-" else float(key[1].split()[1]), key[2])], \
        cache[(None if key[0] == "-" else float(key[0].split()[1]), None if key[1] == "-" else float(key[1].split()[1]), key[3])]
    for wn, (a, b) in (("IS 10-23", WIN["IS 10-23"]), ("OOS 24+", WIN["OOS 24+"])):
        print(f"  legs {wn}: long {st(cut(L, a, b))} short {st(cut(S, a, b))} SPY {st(cut(spym, a, b))}")
ser[best].to_csv(os.path.join(D, "ls_best.csv"))
