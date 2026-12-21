# 2020+ portfolio on REAL quotes (1.1x calls, cache hits only): exit RSI > 70 or N sessions; daily marks at the mid; size cut after losses
import os, pandas as pd, numpy as np
exec(open("engine/experiments/leaps_bounce.py").read().split("rows = []")[0])
real = pd.read_pickle(PKL).sort_values(["entry", "tk"], kind="stable").query("~idx")   # stock bands only (index bands: 17 trades)
T = []
if os.environ.get("STOCK"):                                                     # buy the stock instead: close of the entry day, 252 sessions of closes
    leg = lambda tk, f, x: (lambda a: (a.iloc[0], a, a, None))(setup(tk).adj_close[f:].iloc[:253])
GATES = ["QQQ below 200d", "VIX 15% off its 10d peak", "QQQ RSI x SMA14 in 5d", "SPY weekly RSI < 40", "wRSI > its EMA9", "QQQ <= -20%", "stress"]
for e in real.itertuples():
    try:
        cost, mid, bid, exp = leg(e.tk, e.entry, X)
    except Exception:
        continue
    a = setup(e.tk).adj_close; d = a.diff()
    rsi = (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean())).reindex(mid.index)
    g = tuple(r[(r.t == e.tk) & (r.idx == e.idx) & (r.band == e.band) & (r.date < e.entry)].iloc[-1][GATES])     # the signal row's regime gates
    h = first((rsi > 70) & (mid.index > e.entry))
    tp = first(mid >= 2 * cost)
    for n in (42, 63, 9999):
        tn = mid.index[min(n, len(mid) - 1)]; x = min(h or tn, tn)
        T.append((e.band, f"RSI>70/{n}d", e.entry, x, (mid[x] if x == h else bid[x]) / cost - 1, mid / cost) + g)
    x = tp or mid.index[-1]
    T.append((e.band, "TP+100%", e.entry, x, 1 if tp is not None else mid[x] / cost - 1, mid / cost) + g)
    s = first(bid <= .5 * cost)
    x = min(tp or mid.index[-1], s or mid.index[-1])
    T.append((e.band, "TP+100%/-50%", e.entry, x, 1 if x == tp else bid[x] / cost - 1 if x == s else mid[x] / cost - 1, mid / cost) + g)
    end = mid.index[-1]
    if os.environ.get("STOCK"):                                                 # stock exits: TP +10..40% (close), optional -20% stop (close), time stop
        s = first(mid <= .8 * cost)
        for lv in (.1, .2, .3, .4):
            t = first(mid >= (1 + lv) * cost)
            for n in (21, 42, 63, 126, 252):
                tn = mid.index[min(n, len(mid) - 1)]
                for st, z in (("", None), ("/-20%", s)):
                    x = min(t or tn, z or tn, tn)
                    T.append((e.band, f"S TP+{lv:.0%}{st}/{n}d", e.entry, x, lv if x == t else mid[x] / cost - 1, mid / cost) + g)
    for lv in (.5, 1.5, 2, 3, 4, 5):
        t = first(mid >= (1 + lv) * cost)
        T.append((e.band, f"TP+{lv:.0%}", e.entry, t or end, lv if t is not None else mid[end] / cost - 1, mid / cost) + g)
    for n in (126, 189):
        tn = mid.index[min(n, len(mid) - 1)]; x = min(tp or tn, tn)
        T.append((e.band, f"TP+100%/{n}d", e.entry, x, 1 if x == tp else bid[x] / cost - 1, mid / cost) + g)
    t3 = first(mid >= 4 * cost)
    for n in (189, 210, 231, 252, 273):
        tn = mid.index[min(n, len(mid) - 1)]; x = min(t3 or tn, tn)
        T.append((e.band, f"TP+300%/{n}d", e.entry, x, 3 if x == t3 else bid[x] / cost - 1, mid / cost) + g)
    for lv in (2.5, 3.5):
        tl = first(mid >= (1 + lv) * cost)
        for n in (210, 231):
            tn = mid.index[min(n, len(mid) - 1)]; x = min(tl or tn, tn)
            T.append((e.band, f"TP+{lv:.0%}/{n}d", e.entry, x, lv if x == tl else bid[x] / cost - 1, mid / cost) + g)
    if tp is not None and tp < end:                                            # roll-up, real marks of the 1.2x call (cache hits only)
        try:
            nx = leg(e.tk, setup(e.tk).index[setup(e.tk).index > tp][0], .2)
        except Exception:
            nx = None
        if nx:
            T.append((e.band, "roll-up real", e.entry, nx[1].index[-1], nx[1].iloc[-1] / nx[0], pd.concat([mid[mid.index <= tp] / cost, 1 + nx[1] / nx[0]])) + g)
    else:
        T.append((e.band, "roll-up real", e.entry, end, mid[end] / cost - 1, mid / cost) + g)
    if tp is not None and tp < end:                                            # roll-up: second leg (1.2x, 1y) marked linearly from 2x to its final value
        rv = 1 + real.loc[e.Index, "roll-up at +100%"]
        o = min(tp + pd.Timedelta(days=365), setup(e.tk).index[-1])
        lin = pd.Series([2.0, rv], [tp, o]).reindex(pd.bdate_range(tp, o)).interpolate()
        T.append((e.band, "roll-up", e.entry, o, rv - 1, pd.concat([mid[mid.index < tp] / cost, lin])) + g)
    else:
        T.append((e.band, "roll-up", e.entry, end, mid[end] / cost - 1, mid / cost) + g)
    for arm, tr in ((2, .7), (1.5, .75)):                                       # trailing stop: armed at +100% / +50%, sell at the bid 30% / 25% off the peak mid
        pk = mid.cummax(); t = first((pk >= arm * cost) & (bid <= tr * pk))
        T.append((e.band, f"trail {1 - tr:.0%} from +{arm - 1:.0%}", e.entry, t or end, (bid[t] if t is not None else mid[end]) / cost - 1, mid / cost) + g)
T = pd.DataFrame(T, columns=["band", "ex", "entry", "out", "ret", "path"] + GATES)
print("bands so far:", sorted(T.band.unique()), "trades/exit", len(T) // T.ex.nunique())
deep = T.band.isin([-.5, -.4])                                                  # mix: TP +100% on deep bands, RSI > 70 or 42d on the rest
T = pd.concat([T] + [T[(deep & (T.ex == a)) | (~deep & (T.ex == b))].assign(ex=n) for n, a, b in (
    ("mix", "TP+100%", "RSI>70/42d"), ("mix TP50", "TP+100%", "TP+50%"), ("mix TP300", "TP+300%", "RSI>70/42d"), ("mix TP300/252d", "TP+300%/252d", "RSI>70/42d"))]).sort_values("entry", kind="stable").reset_index(drop=True)
if os.environ.get("YEARS"):                                                     # mean return per trade % by entry year, -50/-40
    d = T[T.band.isin([-.5, -.4]) & T.ex.isin(["TP+50%", "TP+100%", "TP+200%", "TP+300%", "TP+300%/210d"])]
    print(d.pivot_table("ret", d.entry.dt.year, "ex").mul(100).round(0).assign(n=d[d.ex == "TP+100%"].groupby(d.entry.dt.year).size()).to_string())
if os.environ.get("DROP"):                                                      # robustness: drop the DROP best trades per exit, deep and shallow bands apart
    T = T.drop(T.groupby(["ex", T.band.isin([-.5, -.4])]).ret.nlargest(int(os.environ["DROP"])).index.get_level_values(-1))
if os.environ.get("WF"):                                                        # walk-forward: mean return per trade %, -50/-40, entries before 2023 vs 2023+
    d = T[T.band.isin([-.5, -.4]) & T.ex.str.startswith("TP")]
    print(d.pivot_table("ret", "ex", d.entry.dt.year >= 2023, aggfunc=["mean", "size"]).mul([100, 100, 1, 1]).round(0).sort_values(("mean", False)).to_string())
M = {}
ALL, S = sorted(T.band.unique()), eval(os.environ["S"]) if os.environ.get("S") else ((.2, 1.), (.33, 1.)) if os.environ.get("STOCK") else ((.05, .25), (.06, .3), (.08, .4), (.1, .4))
JOBS = ([(b, ex, "", s, md) for b in ([-.5, -.4], [-.3, -.25, -.2], ALL) for ex in T.ex.unique() for s in S
         for md in ("flat", "half after 2 of 3 lost", "half in 10% DD", "deep 2x", "deep 2x, half in 10% DD")] if not os.environ.get("GATE") else
        [(b, ex, gt, s, "flat") for b, ex in (([-.5, -.4], "TP+100%"), ([-.5, -.4], "TP+100%/-50%"), (ALL, "mix"), ([-.5, -.4], "TP+300%/210d"), ([-.3, -.25, -.2], "TP+300%/210d"), ([-.3, -.25, -.2], "RSI>70/42d"), ([-.3, -.25, -.2], "TP+100%"), (ALL, "TP+300%/210d"))
         for gt in [""] + GATES + ["not " + x for x in GATES] for s in S])                  # GATE=1: regime gates on the signal row
for bands, ex, gt, (w, cap), mode in JOBS:
    q = T[T.band.isin(bands) & (T.ex == ex)]
    q = q[q[gt.removeprefix("not ")] != gt.startswith("not ")] if gt else q
    if len(q) < 10:
        continue
    cash, pos, book, lost, peak = 1.0, [], [], [], 1.0
    for e in q.itertuples():
        for p in [p for p in pos if p[0] <= e.entry]:
            cash += p[1] * (1 + p[2]); pos.remove(p); lost.append(p[2] < 0)
        nav = cash + sum(o[1] for o in pos); peak = max(peak, nav)       # open calls at cost
        k = .5 if (mode.endswith("lost") and sum(lost[-3:]) >= 2) or (mode.endswith("DD") and nav < .9 * peak) else 1
        k *= 2 if mode.startswith("deep") and e.band in (-.5, -.4) else 1
        amt = max(min(k * w * nav, cash, cap * nav - sum(o[1] for o in pos)), 0)
        cash -= amt; pos.append((e.out, amt, e.ret)); book.append((e.entry, e.out, amt, e.ret, e.path))
    days = pd.bdate_range(q.entry.min(), max(b[1] for b in book))
    m = pd.Series(1.0, days)
    for f, o, am, rt, pth in book:
        m += am * ((1 + rt) * (days >= o) - (days >= f)) + am * pth.reindex(days).ffill().where((days >= f) & (days < o)).fillna(0)
    M[(str(bands), ex, w, mode, gt)] = m; yrs = (days[-1] - days[0]).days / 365.25
    print(f"{str(bands):28} {ex:12} w {w:.0%} cap {cap:.0%} {mode:24} {gt:26}: CAGR {m.iloc[-1] ** (1 / yrs) * 100 - 100:6.1f}  DD {(m / m.cummax() - 1).min() * 100:6.1f}  n {len(q)}")
if os.environ.get("SLEEVE"):                                                    # half the capital each: -50/-40 book and -30/-25/-20 book, not rebalanced
    for (b1, e1), (b2, e2) in ((([-.5, -.4], "TP+300%/210d"), ([-.3, -.25, -.2], "RSI>70/42d")), (([-.5, -.4], "TP+300%/210d"), ([-.3, -.25, -.2], "RSI>70/63d")), (([-.5, -.4], "TP+100%"), ([-.3, -.25, -.2], "RSI>70/42d"))):
        for w in (.05, .08):
            a, b = M[(str(b1), e1, w, "flat", "")], M[(str(b2), e2, w, "flat", "")]
            ix = a.index.union(b.index); m = .5 * a.reindex(ix).ffill().fillna(1) + .5 * b.reindex(ix).ffill().fillna(1)
            yrs = (ix[-1] - ix[0]).days / 365.25
            print(f"sleeves {e1} deep + {e2} shallow, w {w:.0%}: CAGR {m.iloc[-1] ** (1 / yrs) * 100 - 100:.1f}  DD {(m / m.cummax() - 1).min() * 100:.1f}")
