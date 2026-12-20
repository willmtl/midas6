# 2020+ portfolio on REAL quotes (1.1x calls, cache hits only): exit RSI > 70 or N sessions; daily marks at the mid; size cut after losses
import pandas as pd, numpy as np
exec(open("engine/experiments/leaps_bounce.py").read().split("rows = []")[0])
real = pd.read_pickle(data.ROOT / "leaps_bounce.pkl").sort_values(["entry", "tk"], kind="stable")
T = []
for e in real.itertuples():
    try:
        cost, mid, bid, exp = leg(e.tk, e.entry, .1)
    except Exception:
        continue
    a = setup(e.tk).adj_close; d = a.diff()
    rsi = (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean())).reindex(mid.index)
    h = first((rsi > 70) & (mid.index > e.entry))
    tp = first(mid >= 2 * cost)
    for n in (42, 63, 9999):
        tn = mid.index[min(n, len(mid) - 1)]; x = min(h or tn, tn)
        T.append((e.band, f"RSI>70/{n}d", e.entry, x, (mid[x] if x == h else bid[x]) / cost - 1, mid / cost))
    x = tp or mid.index[-1]
    T.append((e.band, "TP+100%", e.entry, x, 1 if tp is not None else mid[x] / cost - 1, mid / cost))
T = pd.DataFrame(T, columns=["band", "ex", "entry", "out", "ret", "path"])
print("bands so far:", sorted(T.band.unique()), "trades/exit", len(T) // 4)
deep = T.band.isin([-.5, -.4])                                                  # mix: TP +100% on deep bands, RSI > 70 or 42d on the rest
T = pd.concat([T, T[(deep & (T.ex == "TP+100%")) | (~deep & (T.ex == "RSI>70/42d"))].assign(ex="mix")]).sort_values("entry", kind="stable")
for bands in ([-.5, -.4], sorted(T.band.unique())):
    for ex in T.ex.unique():
        for (w, cap), mode in [(s, md) for s in ((.05, .25), (.08, .4)) for md in ("flat", "half after 2 of 3 lost", "half in 10% DD", "deep 2x", "deep 2x, half in 10% DD")]:
            q = T[T.band.isin(bands) & (T.ex == ex)]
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
            yrs = (days[-1] - days[0]).days / 365.25
            print(f"{str(bands):28} {ex:12} w {w:.0%} cap {cap:.0%} {mode:24}: CAGR {m.iloc[-1] ** (1 / yrs) * 100 - 100:6.1f}  DD {(m / m.cummax() - 1).min() * 100:6.1f}  n {len(q)}")
