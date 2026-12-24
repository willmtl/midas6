"""Combined system from sections 7-9: SPY core + weak-market dip buys.
Inside QQQ weak spells (below 200d or 10%+ off its high), buy a stock on the first day RSI(2) < 5, next open; exit at a
target or day 42. Names: fixed core 7 (ORCL NKE TGT LOW IBM META AVGO, picked in-sample), walk-forward top 7 by
beta-adjusted 42d spell alpha t-stat (only spells finished 42d before the entry, >= 3 spells), or all 68.
5 slots of 20%; an idle slot holds SPY. Same signal day: lowest RSI(2) first. Same 68 survivors, no costs.
Run: deck-stack exec backend -- python weak_combo.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
CORE = "ORCL NKE TGT LOW IBM META AVGO".split()
px = yf.download(ST + ["QQQ", "SPY"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
q = px["QQQ"].Close.dropna()
ix, N = q.index, len(q)
weak = ((q < q.rolling(200).mean()) | (q / q.rolling(252, min_periods=1).max() - 1 <= -.1)).values
run = (pd.Series(weak) != pd.Series(weak).shift()).cumsum().values
age = pd.Series(weak.astype(int)).groupby(run).cumsum().values  # day number inside the weak spell
rq, qo = q.pct_change(), px["QQQ"].Open.reindex(ix).values
spy_o, spy_c = px["SPY"].Open.reindex(ix).values, px["SPY"].Close.reindex(ix).values
D = {t: px[t].reindex(ix) for t in ST}

# per-spell beta-adjusted 42d alpha (as qqq_weak_who.py), available 42 sessions after the spell ends
sp = pd.Series(run, ix)[weak & (ix >= "1999-01-01")]
sp = sp[sp.groupby(sp).transform("size") >= 20]
avail = pd.Series([ix.get_loc(sp[sp == s].index[-1]) + 42 for s in sp.unique()], sp.unique())
qf = q.shift(-42) / pd.Series(qo, ix).shift(-1) - 1
SA = {}
for t in ST:
    C = D[t].Close
    b = C.pct_change().rolling(252).cov(rq) / rq.rolling(252).var()
    SA[t] = (C.shift(-42) / D[t].Open.shift(-1) - 1 - b * qf)[sp.index].groupby(sp).mean()
SA = pd.DataFrame(SA)  # spell x stock


def top7(d):
    a = SA.loc[avail.index[avail.values <= d]]
    a = a.loc[:, a.count() >= 3]
    return set((a.mean() / a.std() * a.count() ** .5).nlargest(7).index) if len(a) >= 3 else set()


def dip(t):  # dip triggers, each on the first day it holds
    C = D[t].Close
    dc = C.diff()
    rsi = lambda n: 100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=1 / n).mean() / (-dc.clip(upper=0)).ewm(alpha=1 / n).mean())
    return {"RSI(2) < 5": rsi(2), "RSI(14) < 30": rsi(14) - 25, "RSI(14) < 25": rsi(14) - 20, "3 down closes": (dc < 0).rolling(3).sum().rsub(3) * 100,
            "5d return <= -8%": 5 + (C.pct_change(5) * 100 + 8) * 5 / 8, "Bollinger z < -2": 5 + ((C - C.rolling(20).mean()) / C.rolling(20).std() + 2) * 5 / 2,
            "21d alpha z <= -2.5": 7.5 + alpha_z(t),
            "RSI(2) < 5 & alpha z <= -1": rsi(2).where(alpha_z(t) <= -1), "RSI(14) < 30 & alpha z <= -1": (rsi(14) - 25).where(alpha_z(t) <= -1)}


def alpha_z(t):  # trailing 21d beta-adjusted alpha vs QQQ, in units of its own prior 252d volatility (alpha_events.py)
    r = D[t].Close.pct_change()
    a = r - (r.rolling(252).cov(rq) / rq.rolling(252).var()).shift(1) * rq
    return a.rolling(21).sum() / (a.rolling(252).std().shift(1) * 21 ** .5)


def build(trig):
    cand = []  # (signal day, score, ticker); score < 5 fires, lowest first
    for t in ST:
        x = dip(t)[trig].values
        s = x < 5
        s = s & ~np.r_[False, s[:-1]] & weak
        cand += [(i, x[i], t) for i in np.flatnonzero(s) if 252 <= i < N - 1 and ix[i].year >= 1999 and not np.isnan(D[t].Open.values[i + 1])]
    return sorted(cand)


cand = build("RSI(2) < 5")


def sim(names, tp=None, H=42, minage=1, slots=5, pri=None, stop=None):  # pri(t, d): higher is bought first; default lowest score
    eq, sl, trades = np.full(N, np.nan), [[1 / slots, None] for _ in range(slots)], []  # sleeve: [value, open trade]
    held = set()
    by_day = pd.DataFrame(cand, columns=["i", "r", "t"]).groupby("i")
    start = ix.get_loc(ix[ix >= "1999-01-01"][0])
    eq[start - 1] = 1.0  # base at the prior close, so the first 1999 session is booked
    for d in range(start, N):
        for s in sl:  # mark / exit
            tr = s[1]
            if tr is None:
                s[0] *= spy_c[d] / spy_c[d - 1]
                continue
            t, e, i0, last = tr
            o, h, c = D[t].Open.values, D[t].High.values, D[t].Close.values
            x = None
            g_ = tp(t, i0 - 1) if callable(tp) else tp  # tp(t, signal day): per-trade target
            if g_ and d >= i0 and h[d] >= e * (1 + g_):
                x = max(e * (1 + g_), o[d])
            elif d - (i0 - 1) >= H or d == N - 1 or (stop and c[d] <= e * (1 - stop)):  # stop: sell at that close
                x = c[d] if not np.isnan(c[d]) else last
            px_ = x if x is not None else (c[d] if not np.isnan(c[d]) else last)
            s[0] *= px_ / last
            tr[3] = px_
            if x is not None:
                trades.append((ix[i0], t, x / e - 1))
                held.discard(t)
                s[1] = None
        eq[d] = sum(s[0] for s in sl)
        if d + 1 >= N or d not in by_day.groups or age[d] < minage:
            continue
        pick = names(d)
        g = by_day.get_group(d)
        g = g.assign(r=[-pri(t, d) for t in g.t]) if pri else g
        for _, r, t in g.sort_values("r").itertuples(index=False):
            free = [s for s in sl if s[1] is None]
            if not free or t not in pick or t in held:
                continue
            s, e = free[0], D[t].Open.values[d + 1]
            s[0] *= spy_o[d + 1] / spy_c[d]  # sell SPY at the next open; mark the stock from its open
            s[1] = [t, e, d + 1, e]
            held.add(t)
    E = pd.Series(eq, ix).dropna()
    T = pd.DataFrame(trades, columns=["date", "t", "r"])
    return E, T


def W(E, a, b):  # window [a, b] with its base at the prior close (CAGR/DD need the starting equity)
    return E[E.index[max(E.index.searchsorted(pd.Timestamp(a)) - 1, 0)]:b]


def stats(E):
    y = (E.index[-1] - E.index[0]).days / 365.25
    return (E.iloc[-1] / E.iloc[0]) ** (1 / y) * 100 - 100, (E / E.cummax() - 1).min() * 100


spy = pd.Series(spy_c, ix)
rows = []
for lab, f in {"core 7 (in-sample)": lambda d: set(CORE), "walk-forward top 7": top7, "all 68": lambda d: set(ST)}.items():
    for tp in (None, .1, .15):
        for ma in (1, 20):
            E, T = sim(f, tp, minage=ma)
            r = [lab, f"+{tp:.0%}" if tp else "none", ma, len(T), T.r.mean() * 100, (T.r > 0).mean() * 100]
            for a, b in (("1999", "2026"), ("1999", "2012"), ("2013", "2026")):
                r += list(stats(W(E, a, b)))
            rows.append(r)
for a, b in (("1999", "2026"), ("1999", "2012"), ("2013", "2026")):
    print(f"SPY buy and hold {a}-{b}: CAGR {stats(W(spy, a, b))[0]:.1f}%, DD {stats(W(spy, a, b))[1]:.0f}%")
R = pd.DataFrame(rows, columns=["names", "target", "spell day >=", "trades", "mean%", "win%", "CAGR", "DD",
                                "CAGR 99-12", "DD 99-12", "CAGR 13-26", "DD 13-26"])
print(R.round(1).to_string(index=False))
print("\nwalk-forward top 7 now:", sorted(top7(N - 1)))

print("\nall 68, spell day >= 1: robustness of target x slots (CAGR / DD, 1999-2026 | 1999-2012 | 2013-2026)")
for tp in (.12, .15, .2, .25):
    for n in (3, 5, 8):
        E, T = sim(lambda d: set(ST), tp, slots=n)
        print(f"  +{tp:.0%} {n} slots: {len(T)} trades, mean {T.r.mean() * 100:.1f}%, " + " | ".join(
            "%.1f / %.0f" % stats(W(E, a, b)) for a, b in (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))))

print("\nall 68, 5 slots: dip trigger x target (signals/yr in weak spells, trades, mean, win, CAGR / DD 99-26 | 99-12 | 13-26)")
for trig in dip(ST[0]):
    cand = build(trig)
    for tp in (None, .12, .15, .2):
        E, T = sim(lambda d: set(ST), tp)
        print(f"  {trig:17} {'+%d%%' % (tp * 100) if tp else 'none':5} {len(cand) / 28:5.0f}/yr {len(T):4} {T.r.mean() * 100:5.1f}% {(T.r > 0).mean() * 100:3.0f}%  " + " | ".join(
            "%.1f / %.0f" % stats(W(E, a, b)) for a, b in (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))))

# past beta-adjusted alpha as the pick order (all 68): trailing 1y / 3y daily alpha vs QQQ (beta same window), past weak-spell alpha t
TA = {}
for n in (252, 756):
    TA[n] = pd.DataFrame({t: (lambda r: r.rolling(n).mean() - r.rolling(n).cov(rq) / rq.rolling(n).var() * rq.rolling(n).mean())(
        D[t].Close.pct_change()) * 252 for t in ST}).values


def spell_t(t, d):
    a = SA.loc[avail.index[avail.values <= d], t].dropna()
    return a.mean() / a.std() * len(a) ** .5 if len(a) >= 3 else -9


col = {t: k for k, t in enumerate(ST)}
P = {"lowest score (base)": None, "trailing 1y alpha": lambda t, d: np.nan_to_num(TA[252][d, col[t]], nan=-9),
     "trailing 3y alpha": lambda t, d: np.nan_to_num(TA[756][d, col[t]], nan=-9), "past weak-spell alpha t": spell_t,
     "LOWEST trailing 1y alpha": lambda t, d: -np.nan_to_num(TA[252][d, col[t]], nan=9)}
print("\nall 68, 5 slots: pick order by past alpha (trades, mean, win, CAGR / DD 99-26 | 99-12 | 13-26)")
for trig in ("RSI(2) < 5", "Bollinger z < -2", "21d alpha z <= -2.5"):
    cand = build(trig)
    for lab, f in P.items():
        for tp in (None, .12, .15, .2):
            E, T = sim(lambda d: set(ST), tp, pri=f)
            print(f"  {trig:16} {lab:24} {'+%d%%' % (tp * 100) if tp else 'none':5} {len(T):4} {T.r.mean() * 100:5.1f}% {(T.r > 0).mean() * 100:3.0f}%  " + " | ".join(
                "%.1f / %.0f" % stats(W(E, a, b)) for a, b in (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))))

print("\nalpha-drop + RSI, all 68, 5 slots (trades, mean, win, CAGR / DD 99-26 | 99-12 | 13-26)")
ad = [(i, r - 1000, t) for i, r, t in build("21d alpha z <= -2.5")]  # alpha-drops bought first
for lab, c in {"alpha-drop first, then RSI(2) < 5": ad + build("RSI(2) < 5"),
               "alpha-drop first, then RSI(14) < 30": ad + build("RSI(14) < 30"),
               "RSI(2) < 5 & alpha z <= -1": build("RSI(2) < 5 & alpha z <= -1"),
               "RSI(14) < 30 & alpha z <= -1": build("RSI(14) < 30 & alpha z <= -1")}.items():
    cand = sorted(c)
    for tp in (None, .12, .15, .2):
        E, T = sim(lambda d: set(ST), tp)
        print(f"  {lab:36} {'+%d%%' % (tp * 100) if tp else 'none':5} {len(cand) / 28:4.0f}/yr {len(T):4} {T.r.mean() * 100:5.1f}% {(T.r > 0).mean() * 100:3.0f}%  " + " | ".join(
            "%.1f / %.0f" % stats(W(E, a, b)) for a, b in (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))))
