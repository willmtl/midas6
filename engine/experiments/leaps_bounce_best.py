# Best mid within 21 sessions of the entry, real quotes (cache hits only); env as leaps_bounce.py (X, DTE, TRIG, TB)
import pandas as pd
exec(open("engine/experiments/leaps_bounce.py").read().split("rows = []")[0])
real = pd.read_pickle(PKL).query("~idx")
b = []
for e in real.itertuples():
    lg = leg(e.tk, e.entry, X)
    if lg is not None:
        b.append((e.band, lg[1].iloc[:22].max() / lg[0] - 1, lg[1].iloc[min(21, len(lg[1]) - 1)] / lg[0] - 1))
b = pd.DataFrame(b, columns=["band", "best", "day21"])
for k, z in [*b.groupby("band"), ("all", b)]:
    print(f"{k!s:>5} n {len(z):>3}  median best {z.best.median():+.0%}  day 21 {z.day21.median():+.0%}  "
          + "  ".join(f"+{lv:.0%} {(z.best >= lv).mean():.0%}" for lv in (.25, .5, 1, 2)))
