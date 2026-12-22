# Best mid within 21 sessions of the entry, real quotes (cache hits only); env as leaps_bounce.py (X, DTE, TRIG, TB); SHORT=.2: call spread
import pandas as pd
exec(open("engine/experiments/leaps_bounce.py").read().split("rows = []")[0])
real = pd.read_pickle(PKL).query("~idx")
SHORT = __import__("os").environ.get("SHORT")
if SHORT:   # call debit spread: also sell the 1+SHORT call, same expiry; closing buys it back at its ask (~2 * mid - bid)
    long_leg, SHORT = leg, float(SHORT)
    def leg(tk, f, x):
        a, b = long_leg(tk, f, x), long_leg(tk, f, SHORT)
        if a is None or b is None or a[3] != b[3] or abs(ROW[tk, f, SHORT]["strike"] / ROW[tk, f, SHORT]["spot"] - 1 - SHORT) > .05:
            return None
        return a[0] - b[0], a[1] - b[1], a[2] - (2 * b[1] - b[2]), a[3]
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
from engine import vol
def ivr(tk, f):
    """IV rank on f: 30d ATM call IV vs its prior 252 sessions, from cached EOD chains (None if not cached)"""
    p = data.ROOT / "chain_eod" / tk
    g = [pd.read_parquet(q) for y in (f.year - 1, f.year) for q in [q for q in sorted(p.glob(f"{y}*.parquet")) if "_dte" not in q.name][-1:]]   # newest cache file of the year (not a short-DTE _dteN copy, which sorts last)
    if not g:
        return None
    g = pd.concat(g).astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]"}).query("right == \"C\" and bid > 0 and date <= @f")
    g = g[(g.date > f - pd.Timedelta(days=380)) & ((g.expiration - g.date).dt.days.between(20, 45))]
    g = g.assign(S=g.date.map(setup(tk).close), dte=(g.expiration - g.date).dt.days)
    g = g.loc[(g.dte - 30).abs().add((g.strike / g.S - 1).abs() * 1e3).groupby(g.date).idxmin()]   # nearest 30d, then nearest ATM
    iv = pd.Series(vol.implied_vol((g.bid + g.ask).values / 2, g.S.values, g.strike.values, g.dte.values / 365, "C"), g.date.values).dropna()
    if len(iv) < 150 or iv.index[-1] != f:
        return None
    return (iv.iloc[-1] - iv.min()) / (iv.max() - iv.min())
R, W = {}, []   # W: per trade, for the worst-trade table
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
        R.setdefault(f"call +{tp:.0%} / -50%", []).append(mid[s] / cost - 1 if s is not None and (t is None or s < t) else tp if t is not None else end)
    for sg in (.1, .15, .2):
        R.setdefault(f"stock +{sg:.0%}", []).append(sell(fst(px >= (1 + sg) * px.iloc[0])))
    pk = mid.cummax()                                                     # trail: once +50%, sell 25% off the peak
    R.setdefault("trail 25% after +50%", []).append(sell(fst((pk >= 1.5 * cost) & (mid <= .75 * pk))))
    R.setdefault("hold 21 sessions (bid)", []).append(end)
    for sl in (.3, .4):   # call stop at the mid, else hold 21
        R.setdefault(f"hold 21, call stop -{sl:.0%}", []).append(sell(fst(mid <= (1 - sl) * cost)))   # stop fills at the trigger-day mid (gaps through)
    for sl in (.1, .15):  # stock closes sl below entry: sell the call at that day's mid, else hold 21
        R.setdefault(f"hold 21, stock stop -{sl:.0%}", []).append(sell(fst(px <= (1 - sl) * px.iloc[0])))
    c = setup(e.tk).adj_close[:e.entry]
    R.setdefault("iv", []).append(ROW[e.tk, e.entry, X]["iv"])
    R.setdefault("ivr", []).append(ivr(e.tk, e.entry))
    R.setdefault("iv/rv20", []).append(R["iv"][-1] / (c.pct_change().iloc[-20:].std() * 252 ** .5))
    Q = setup("QQQ").adj_close[:e.entry]
    qx = setup("QQQ").adj_close.reindex(mid.index).ffill()
    W.append((e.tk, e.entry.date(), e.band, end, px.min() / px.iloc[0] - 1, px.iloc[-1] / px.iloc[0] - 1, R["iv"][-1], R["ivr"][-1],
              Q.iloc[-1] / Q.iloc[-50:].mean() - 1, Q.iloc[-1] / Q.iloc[-252:].max() - 1, c.iloc[-1] / c.iloc[-6] - 1,
              qx.min() / qx.iloc[0] - 1, qx.iloc[-1] / qx.iloc[0] - 1))
print("\nexits inside 21 sessions, per trade:")
for k, v in R.items():
    v = pd.Series(v)
    print(f"  {k:<24} mean {v.mean():+5.0%}  median {v.median():+5.0%}  win {(v > 0).mean():4.0%}  worst {v.min():+5.0%}")

# Overpaying? exit means by entry IV and by IV / 20-day realized vol, in terciles
R = pd.DataFrame(R).astype(float)
for v in ("iv", "iv/rv20", "ivr"):
    g = R.drop(columns=["iv", "iv/rv20", "ivr"]).groupby(pd.qcut(R[v], 3), observed=True)
    print(f"\nby {v} tercile (n {R[v].notna().sum() // 3}/tercile), mean per trade:")
    print(g.mean().T.map("{:+.0%}".format).to_string())

# Worst trades: what they share (stock low / day 21 within 21 sessions; QQQ vs its 50d avg and 252d high; stock 5d return into entry)
W = pd.DataFrame(W, columns=["tk", "entry", "band", "hold21", "stock low", "stock d21", "iv", "ivr", "QQQ/50d", "QQQ off high", "stock 5d",
                      "QQQ low", "QQQ d21"])
print("\nworst 12 by hold 21 (bid):")
print(W.sort_values("hold21").head(12).round(2).to_string(index=False))
print("\nmedians, worst 12 vs the rest:")
w = W.hold21.rank() <= 12
print(pd.concat([W[w].median(numeric_only=True), W[~w].median(numeric_only=True)], axis=1, keys=["worst 12", "rest"]).round(2).T.to_string())
# Did QQQ keep falling? hold 21 by QQQ's move over the same 21 sessions (hindsight, not a filter)
print("\nhold 21 by QQQ over the trade (n, mean, median, worst):")
print(W.groupby(pd.cut(W["QQQ d21"], [-1, -.05, 0, .05, 1]), observed=True).hold21.agg(["size", "mean", "median", "min"]).round(2).to_string())
print(f"corr hold21 vs QQQ d21 {W.hold21.corr(W['QQQ d21']):.2f}, vs stock d21 {W.hold21.corr(W['stock d21']):.2f}")

# Filters against the worst trades: mean / median / worst hold 21 and call +25%, kept vs skipped
W["tp25"] = R["call +25%"].values
F = {"iv <= .50": W.iv <= .5, "ivr <= .52": W.ivr <= .52, "QQQ off high > -20%": W["QQQ off high"] > -.2,
     "QQQ off high > -20% or iv <= .45": (W["QQQ off high"] > -.2) | (W.iv <= .45), "QQQ/50d <= -5%": W["QQQ/50d"] <= -.05}
print("\nfilters (n, hold 21 mean / median / worst, call +25% mean / worst; kept | skipped):")
for k, m in F.items():
    print(f"  {k:34} " + " | ".join(f"{m.sum() if j else (~m).sum():3} {x.hold21.mean():+.0%} / {x.hold21.median():+.0%} / {x.hold21.min():+.0%}, {x.tp25.mean():+.0%} / {x.tp25.min():+.0%}"
                                     for j, x in ((1, W[m]), (0, W[~m]))))
