# Best mid within 21 sessions of the entry, real quotes (cache hits only); env as leaps_bounce.py (X, DTE, TRIG, TB)
import pandas as pd
exec(open("engine/experiments/leaps_bounce.py").read().split("rows = []")[0])
real = pd.read_pickle(PKL).query("~idx")
mny = lambda e: 1 if leg(e.tk, e.entry, X) is None else ROW[e.tk, e.entry, X]["strike"] / ROW[e.tk, e.entry, X]["spot"] - 1 - X
real = real[[abs(mny(e)) <= .05 for e in real.itertuples()]]   # sparse chains: drop picks >5% off the target strike
b = []
for e in real.itertuples():
    lg = leg(e.tk, e.entry, X)
    if lg is not None:
        b.append((e.band, lg[1].iloc[:22].max() / lg[0] - 1, lg[1].iloc[min(21, len(lg[1]) - 1)] / lg[0] - 1))
b = pd.DataFrame(b, columns=["band", "best", "day21"])
for k, z in [*b.groupby("band"), ("all", b)]:
    print(f"{k!s:>5} n {len(z):>3}  median best {z.best.median():+.0%}  day 21 {z.day21.median():+.0%}  "
          + "  ".join(f"+{lv:.0%} {(z.best >= lv).mean():.0%}" for lv in (.25, .5, 1, 2)))

# Exits inside 21 sessions: targets fill at the mid, the day-21 time stop sells at the bid
def at(s, day):
    return s.index[min(day, len(s) - 1)]
def fst(m):
    return m.idxmax() if m.any() else None
R = {}
for e in real.itertuples():
    lg = leg(e.tk, e.entry, X)
    if lg is None:
        continue
    cost, mid, bid = lg[0], lg[1].iloc[:22], lg[2].iloc[:22]
    px = setup(e.tk).adj_close.reindex(mid.index).ffill()
    end = bid.iloc[-1] / cost - 1                                          # nothing hit: sell at the bid on day 21
    sell = lambda d: mid[d] / cost - 1 if d is not None else end
    for tp in (.25, .5, 1):
        R.setdefault(f"call +{tp:.0%}", []).append(tp if fst(mid >= (1 + tp) * cost) is not None else end)
        s, t = fst(mid <= .5 * cost), fst(mid >= (1 + tp) * cost)
        R.setdefault(f"call +{tp:.0%} / -50%", []).append(-.5 if s is not None and (t is None or s < t) else tp if t is not None else end)
    for sg in (.1, .15, .2):
        R.setdefault(f"stock +{sg:.0%}", []).append(sell(fst(px >= (1 + sg) * px.iloc[0])))
    pk = mid.cummax()                                                     # trail: once +50%, sell 25% off the peak
    R.setdefault("trail 25% after +50%", []).append(sell(fst((pk >= 1.5 * cost) & (mid <= .75 * pk))))
    R.setdefault("hold 21 sessions (bid)", []).append(end)
    c = setup(e.tk).adj_close[:e.entry]
    R.setdefault("iv", []).append(ROW[e.tk, e.entry, X]["iv"])
    R.setdefault("iv/rv20", []).append(R["iv"][-1] / (c.pct_change().iloc[-20:].std() * 252 ** .5))
print("\nexits inside 21 sessions, per trade:")
for k, v in R.items():
    v = pd.Series(v)
    print(f"  {k:<24} mean {v.mean():+5.0%}  median {v.median():+5.0%}  win {(v > 0).mean():4.0%}  worst {v.min():+5.0%}")

# Overpaying? exit means by entry IV and by IV / 20-day realized vol, in terciles
R = pd.DataFrame(R)
for v in ("iv", "iv/rv20"):
    g = R.drop(columns=["iv", "iv/rv20"]).groupby(pd.qcut(R[v], 3), observed=True)
    print(f"\nby {v} tercile (n {len(R) // 3}/tercile), mean per trade:")
    print(g.mean().T.map("{:+.0%}".format).to_string())
