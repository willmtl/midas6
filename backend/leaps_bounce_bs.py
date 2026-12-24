"""Model of engine/experiments/leaps_bounce.py back to 1999: same bounce signals (engine/.cache/bounce_rows.pkl from
bounce_gates.py), same 1-year calls at 1.1/1.2/1.3 x spot and the same exits, but priced with Black-Scholes on yfinance
closes: IV each day = the stock's 63-day realized vol (so the vol crush after the bounce is in), rate = ^IRX, no
dividends, no spread. Compare its 2020+ rows with the real-quote study to see how far off the model is.
  deck-stack exec backend -- python -u leaps_bounce_bs.py"""
import os
import numpy as np
import pandas as pd
import yfinance as yf
from math import erf

cdf = np.vectorize(lambda x: .5 * (1 + erf(x / 2 ** .5)))

BASE = {(False, -.2): "RSI first < 35", (False, -.25): "wRSI first < 35", (False, -.3): "wRSI first < 35", (False, -.4): "RSI first < 30",
        (False, -.5): "RSI first < 25", (True, -.1): "wRSI > 40", (True, -.15): "wRSI first < 35", (True, -.2): "close > 20d", (True, -.3): "close > 20d"}
r = pd.read_pickle("engine/.cache/bounce_rows.pkl")
r = r[np.array([BASE.get((a, b)) == t for a, b, t in zip(r.idx, r.band, r.trig)])].sort_values("date")
r["stress"] = r["VIX > 30"] | r["breadth <= 25%"]
GATES = ["QQQ below 200d", "VIX 15% off its 10d peak", "QQQ RSI x SMA14 in 5d", "SPY weekly RSI < 40", "wRSI > its EMA9", "QQQ <= -20%"]
px = yf.download(sorted(r.t.unique()) + ["^IRX"], start="1996-01-01", auto_adjust=False, progress=False)["Close"]   # split-adjusted price only: a call does not get the dividends
rate = px.pop("^IRX").ffill() / 100
lr = np.log(px).diff()
VOLN = int(os.environ.get("VOLN", 63))                                # IV = realized vol over VOLN sessions
vol = (lr.rolling(VOLN).std() * np.sqrt(252)).clip(lower=.15)
d = px.diff()
rsi = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean())


def bs(s, k, tau, r_, v):
    tau = np.maximum(tau, 1e-6)
    d1 = (np.log(s / k) + (r_ + v * v / 2) * tau) / (v * np.sqrt(tau))
    return s * cdf(d1) - k * np.exp(-r_ * tau) * cdf(d1 - v * np.sqrt(tau))


def leg(t, f, x):
    """(cost, value path) of the 365d call bought at f's close; last day = intrinsic if expired"""
    s = px[t].dropna()
    exp = f + pd.Timedelta(days=365)
    p = s[(s.index >= f) & (s.index <= exp)]
    k = p.iloc[0] * (1 + x)
    v = pd.Series(bs(p.values, k, (exp - p.index).days / 365, rate.reindex(p.index).ffill().values, vol[t].reindex(p.index).values), p.index)
    if exp <= s.index[-1]:
        v.iloc[-1] = max(p.iloc[-1] - k, 0)
    return v.iloc[0], v, exp <= s.index[-1]


def first(m):
    return m.index[m.values.argmax()] if m.any() else None


def trade(t, f, x):
    cost, v, done = leg(t, f, x)
    end = v.iloc[-1] / cost - 1
    out = {"hold to expiry": end}
    for tp in (1, 2, 3):
        out[f"TP +{tp * 100}%"] = tp if first(v >= (1 + tp) * cost) is not None else end
        out[f"exit TP +{tp * 100}%"] = first(v >= (1 + tp) * cost) or v.index[-1]
    out["exit hold to expiry"], out["path"] = v.index[-1], v / cost     # daily value / cost; the portfolio cuts it at each exit
    h, s = first(v >= 2 * cost), first(v <= .5 * cost)
    out["+100% / -50% stop"] = 1 if h is not None and (s is None or h <= s) else v[s] / cost - 1 if s is not None else end
    out["exit +100% / -50% stop"] = min([d for d in (h, s) if d is not None], default=v.index[-1])
    h = first((rsi[t].reindex(v.index) > 70) & (v.index > f))
    out["stock RSI > 70"] = (v[h] if h is not None else v.iloc[-1]) / cost - 1
    out["exit stock RSI > 70"] = h or v.index[-1]
    t6 = v.index[min(126, len(v) - 1)]                                  # time stop: ~6 months
    for name, d in (("RSI > 70 / -50% stop", min([x for x in (h, s) if x is not None], default=v.index[-1])),
                    ("RSI > 70 / 6 months", min(h or t6, t6)), ("TP +100% / 6 months", min(first(v >= 2 * cost) or t6, t6))):
        out[name], out["exit " + name] = (1 if name.startswith("TP") and v[d] >= 2 * cost else v[d] / cost - 1), d
    for lv in (60, 65, 70):                                               # RSI level x time-stop length
        hl = first((rsi[t].reindex(v.index) > lv) & (v.index > f))
        for n in (21, 31, 42, 52, 63, 84, 189):
            tn = v.index[min(n, len(v) - 1)]
            out[f"RSI > {lv} / {n}d"], out[f"exit RSI > {lv} / {n}d"] = v[min(hl or tn, tn)] / cost - 1, min(hl or tn, tn)
    h = first(v >= 2 * cost)
    if h is None or h >= v.index[-1]:
        out["roll-up at +100%"] = end
    else:
        c2, v2, _ = leg(t, v.index[v.index > h][0], .2)
        out["roll-up at +100%"] = 1 + v2.iloc[-1] / c2 - 1
    p = px[t].reindex(v.index)
    return dict(open=not done, stock=p.iloc[-1] / p.iloc[0] - 1, best_stock=p.max() / p.iloc[0] - 1, **out)


rows = []
for (idx, b), g in r.groupby(["idx", "band"]):
    last = {}
    for _, e in g.iterrows():
        s = px[e.t].dropna()
        nxt = s.index[s.index > e.date]
        if not len(nxt) or (e.t in last and s.index.get_loc(nxt[0]) - last[e.t] < 63):
            continue
        last[e.t] = s.index.get_loc(nxt[0])
        for x in (.1, .2, .3):
            rows.append(trade(e.t, nxt[0], x) | dict(t=e.t, entry=nxt[0], idx=idx, band=b, strike=f"{1 + x:.1f}x", stress=e.stress, **e[GATES]))
z = pd.DataFrame(rows)
_dst = f"engine/.cache/leaps_bounce_bs{'' if VOLN == 63 else VOLN}.pkl"
_tmp = str(_dst) + ".tmp"
z.to_pickle(_tmp)
os.replace(_tmp, _dst)
EX = ["hold to expiry", "TP +100%", "TP +200%", "TP +300%", "+100% / -50% stop", "stock RSI > 70", "roll-up at +100%"]
pd.set_option("display.width", 250)
per = {"1999-2012": z.entry < "2013", "2013-2019": (z.entry >= "2013") & (z.entry < "2020-03"), "2020+": z.entry >= "2020-03"}
for lab, m in [("all", z.entry > "1990")] + list(per.items()) + [("+ stress (VIX > 30 or breadth <= 25%)", z.stress)]:
    print(f"\n===== {lab}: mean return per trade % (median) win %")
    print(z[m].groupby(["idx", "band", "strike"]).apply(lambda q: pd.Series(
        {"n": len(q), "stock": round(q.stock.median() * 100), **{c: f"{q[c].mean() * 100:.0f} ({q[c].median() * 100:.0f}) {(q[c] > 0).mean() * 100:.0f}%" for c in EX}})).to_string())

# portfolio: each signal buys 1.1x calls for w of equity (equity = cash + open calls at cost), sold at +100% or expiry.
# Sizing carries open calls at cost; max DD and worst year mark them daily at the BS value ("real. DD" = realized only).
print("\n===== portfolio, 1.1x calls, TP +100%: CAGR %, max DD % (daily marks), realized DD %, worst year %, max open % of equity")
y = z[~z.idx].dropna(subset=["TP +100%"]).sort_values(["entry", "t"], kind="stable")
RUNS = [(b, "", w, c) for b in ([-.5], [-.5, -.4], [-.5, -.4, -.3], [-.5, -.4, -.3, -.25, -.2])
        for w, c in ((.02, 1), (.04, 1), (.06, 1), (.03, .15), (.05, .25), (.05, .15))]
RUNS += [(b, g, w, c) for b in ([-.5, -.4], [-.5, -.4, -.3, -.25, -.2]) for g in GATES + ["not " + g for g in GATES] for w, c in ((.04, 1), (.05, .25))]
W = {"-50 6% / -40 3%": {-.5: .06, -.4: .03}, "-50 8% / -40 4%": {-.5: .08, -.4: .04}, "-50 6% / -40 4% / rest 2%": {-.5: .06, -.4: .04, -.3: .02, -.25: .02, -.2: .02},
     "-50 8% / -40 4% / rest 1%": {-.5: .08, -.4: .04, -.3: .01, -.25: .01, -.2: .01}}
RUNS += [(list(v), k, v, c) for k, v in W.items() for c in (1, .25, .15)]
RUNS += [(b, k, w, c) for b in ([-.5, -.4], [-.5, -.4, -.3, -.25, -.2]) for k in ("1.2x", "1.3x") for w, c in ((.03, .15), (.05, .25))]   # gate = strike label
RUNS += [(b, k + " " + ex, .05, .25, k, ex) for b in ([-.5, -.4], [-.5, -.4, -.3, -.25, -.2]) for k in ("1.1x", "1.3x")
         for ex in ("TP +200%", "TP +300%", "stock RSI > 70", "hold to expiry")]
RUNS += [(list(v), "1.3x " + k, v, c, "1.3x", "TP +100%") for k, v in W.items() for c in (.25, .15)]
RUNS += [(b, f"{k} {ex} @", w, c, k, ex) for b in ([-.5, -.4], [-.5, -.4, -.3, -.25, -.2]) for k in ("1.2x", "1.3x") for ex in ("stock RSI > 70", "+100% / -50% stop")
         for w, c in ((.03, .15), (.05, .25), (.05, .4), (.08, .4))]
RUNS += [(list(v), "1.3x RSI>70 " + k, v, c, "1.3x", "stock RSI > 70") for k, v in W.items() for c in (.25, .4)]
RUNS += [(b, f"1.3x {ex} %", w, c, "1.3x", ex) for b in ([-.5, -.4], [-.5, -.4, -.3, -.25, -.2]) for ex in ("RSI > 70 / 42d", "RSI > 70 / 63d", "RSI > 70 / 84d", "RSI > 70 / 189d")
         for w, c in ((.03, .15), (.05, .25), (.08, .4))]
RUNS += [(b, f"1.3x {ex} cost {hc:.0%} &", .05, .25, "1.3x", ex, hc) for b in ([-.5, -.4], [-.5, -.4, -.3, -.25, -.2]) for ex in ("RSI > 70 / 42d", "RSI > 70 / 63d", "stock RSI > 70")
         for hc in (.05, .1)]
RUNS += [(b, f"1.3x {ex} $", .05, .25, "1.3x", ex) for b in ([-.5, -.4], [-.5, -.4, -.3, -.25, -.2]) for ex in [f"RSI > {lv} / {n}d" for lv in (60, 65, 70) for n in (21, 31, 42, 52, 63)]]
MIX = {-.5: "1.3x", -.4: "1.3x", -.3: "1.1x", -.25: "1.1x", -.2: "1.1x"}
RUNS += [(b, f"{ks} {ex} #", w, c, k, ex) for b in ([-.5, -.4], [-.5, -.4, -.3, -.25, -.2]) for ks, k in (("1.3x", "1.3x"), ("mix", MIX))
         for ex in ("RSI > 70 / -50% stop", "RSI > 70 / 6 months", "TP +100% / 6 months", "stock RSI > 70", "+100% / -50% stop") for w, c in ((.03, .15), (.05, .25), (.08, .4))
         if not (ks == "mix" and len(b) == 2)]
RUNS += [(list(v), f"1.3x {ex} " + n, v, c, "1.3x", ex) for n, v in W.items() for ex in ("RSI > 70 / -50% stop", "+100% / -50% stop") for c in (.25, .4)]
for bands, gate, w, cap, *rest in RUNS:
    k, ex, hc = (rest + [0])[:3] if rest else (gate if gate.endswith("x") else "1.1x", "TP +100%", 0)   # hc = round-trip cost / premium
    q = y[y.band.isin(bands) & (y.strike == (y.band.map(k) if isinstance(k, dict) else k))]
    q = q.assign(out=q["exit " + ex], ret=q[ex] - hc)
    if gate.removeprefix("not ") in GATES:
        q = q[q[gate.removeprefix("not ")].astype(bool) ^ gate.startswith("not ")]
    cash, pos, eq, top, book = 1.0, [], {}, 0, []
    for e in q.itertuples():
        for p in [p for p in pos if p[0] <= e.entry]:
            cash += p[1] * (1 + p[2]); pos.remove(p); eq[p[0]] = cash + sum(o[1] for o in pos)
        if any(o[3] == e.t for o in pos):                 # one open call per name: bands re-fire on the same drawdown
            continue
        nav = cash + sum(o[1] for o in pos)
        amt = max(min((w[e.band] if isinstance(w, dict) else w) * nav, cash, cap * nav - sum(o[1] for o in pos)), 0)   # cap = most of equity in open calls
        cash -= amt; pos.append((e.out, amt, e.ret, e.t)); book.append((e.entry, e.out, amt, e.ret, e.path))
        top = max(top, sum(o[1] for o in pos) / max(nav, 1e-12))
    for p in sorted(pos):
        cash += p[1] * (1 + p[2]); eq[p[0]] = cash + sum(o[1] for o in pos if o[0] > p[0])
    s = pd.Series(eq).sort_index().groupby(level=0).last()
    yrs = (s.index[-1] - q.entry.iloc[0]).days / 365.25
    days = pd.bdate_range(q.entry.iloc[0], s.index[-1])
    m = pd.Series(1.0, days)
    for f, o, a, rt, pth in book:
        m += a * ((1 + rt) * (days >= o) - (days >= f)) + a * (pth - hc).reindex(days).ffill().where((days >= f) & (days < o)).fillna(0)
    print(f"bands {bands} {gate} w {'by band' if isinstance(w, dict) else f'{w:.0%}'} cap {cap:.0%}: CAGR {s.iloc[-1] ** (1 / yrs) * 100 - 100:5.1f}  max DD {(m / m.cummax().clip(lower=1) - 1).min() * 100:6.1f}"
          f"  real. DD {(s / s.cummax().clip(lower=1) - 1).min() * 100:6.1f}  worst year {pd.concat([m.iloc[:1], m.resample('YE').last()]).pct_change().min() * 100:6.1f}  max open {top * 100:3.0f}%  trades {len(q)}")
