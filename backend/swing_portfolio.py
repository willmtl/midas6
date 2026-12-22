"""Portfolio of swing_scanner.py's stock BUY signals since 1999: at most N positions, each 1/N of equity at entry, one per ticker,
signals beyond N skipped (rank: strongest rule first, else alphabetical); cost per round trip. Daily mark-to-market equity at the close."""
import os, numpy as np, pandas as pd, yfinance as yf
from exits import bracket, days
from swing_scanner import ST, scan



def trend(s, d):
    """market switch, research env SW overrides the default d: 'sma200' = close over its 200d simple average, 'ema50/200' = 50d EMA over 200d EMA"""
    k = os.environ.get("SW", d)
    if "/" in k:
        a, b = map(int, k[3:].split("/"))
        return s.ewm(span=a).mean() > s.ewm(span=b).mean()
    return s > (s.ewm(span=int(k[3:])).mean() if k.startswith("ema") else s.rolling(int(k[3:])).mean())


def research(tr, spy):
    """research env: START keeps entries from that date on; MKT sizes entries made with SPY below its 200d (0 skips them); W25 sizes RSI<25 entries"""
    s, m, up = os.environ.get("START", "1999"), float(os.environ.get("MKT", 1)), (spy > spy.rolling(200).mean()).shift()
    tr = [q for q in tr if q[0] >= pd.Timestamp(s) and (m or up.get(q[0], True))]
    return tr, s, {(x[3], x[0]): (float(os.environ.get("W25", 1)) if x[2] == -2 else 1) * (1 if up.get(x[0], True) else m) for x in tr}


def sim(tr, N, cost, spy, park=False, rank=False, w=None, sec=None, cap=99):
    """park: idle cash sits in SPY (bought/sold at the close), or in any price Series given; w: {(ticker, entry): size multiple}; sec: {ticker: sector}, at most cap open per sector"""
    P = park if isinstance(park, pd.Series) else spy if park else pd.Series(1., spy.index)
    E = {}
    for q in tr:
        E.setdefault(q[0], []).append(q)
    cash, op, eq, prev, n = 1 / P.iloc[0], [], [], 1., 0
    Pq = P.iloc[0]   # park price at the previous close: entries fill at the open, so the park is sold before day d moves
    for d in spy.index:
        for a, z, k, t, r, path in sorted(E.get(d, []), key=lambda q: (q[2] if rank else 0, q[3])):   # entries at the open:
            if len(op) < N and t not in {p[0] for p in op} and (sec is None or t not in sec or sum(sec.get(p[0]) == sec.get(t) for p in op) < cap):
                s = min(cash * Pq, prev / N * (w or {}).get((t, a), 1)); cash -= s / Pq; op.append((t, z, s, r, path)); n += 1
        for p in [p for p in op if p[1] <= d]:   # exits settle at day d's close, AFTER the open's entries: a slot and its
            op.remove(p); cash += p[2] * (1 + p[3] - cost) / P[d]   # proceeds free up for the next session, not this one
        prev = cash * P[d] + sum(p[2] * p[4].asof(d) for p in op); eq.append(prev); Pq = P[d]
    e = pd.Series(eq, spy.index)
    return n, 100 * (e.iloc[-1] ** (365.25 / (e.index[-1] - e.index[0]).days) - 1), 100 * (e / e.cummax().clip(lower=1) - 1).min(), e   # base 1 = start cash


if __name__ == "__main__":
    px = yf.download(ST + ["SPY"], start="1998-01-01", auto_adjust=True, progress=False, group_by="ticker")
    EX = {"old: +10/+20, -20 stop": lambda dd: (.2 if dd <= -.4 else .1, -.2), "new: +20, no stop": lambda dd: (float(os.environ.get("TP", .2)), float(os.environ.get("SL", -9)))}
    T = {x: [] for x in EX}
    spy = px["SPY"].Close.loc["1999":]
    H = int(os.environ.get("H", 21))   # exit knobs: H, TP, SL
    F = compile(os.environ.get("FILT", "True"), "FILT", "eval")   # research entry filter on o/h/l/c/i/dd/k
    for t in ST:
        b = px[t].dropna()
        o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
        for d, _, k, dd, *_ in scan(t, b.Close, len(b), float(os.environ.get("DAY", .04)), float(os.environ.get("DAY30", 0)), int(os.environ.get("L35", 35)), int(os.environ.get("L30", 30)), int(os.environ.get("A", 5)), int(os.environ.get("B", 30)), int(os.environ.get("W", 10))):
            i = b.index.get_loc(pd.Timestamp(d))
            if d.year >= 1999 and i + H + 1 <= len(b) and eval(F, dict(o=o, h=h, l=l, c=c, i=i, dd=dd, k=k)):
                for x, f in EX.items():
                    tp, sl = f(dd)
                    n = days(o, h, l, i, H, tp, sl)
                    T[x].append((b.index[i + 1], b.index[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, bracket(o, h, l, c, i, H, tp, sl),
                                 pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1])))
    print(f"SPY buy & hold 1999+: CAGR {100 * ((spy.iloc[-1] / spy.iloc[0]) ** (365.25 / (spy.index[-1] - spy.index[0]).days) - 1):.1f}%  max DD {100 * (spy / spy.cummax() - 1).min():.0f}%")
    print("exit                     N  trades  cash idle: CAGR maxDD   ranked        idle in SPY   ranked   (cost 0.2%)")
    if os.environ.get("GRID"):   # quick: only the playbook (no RSI<25, idle in SPY above its 200d), N=7
        s0 = px["SPY"].Close.dropna()
        tp = (1 + s0.pct_change().fillna(0) * trend(s0, "sma200").shift().fillna(False)).cumprod().loc["1999":]
        tr = [q for q in T[list(EX)[-1]] if q[2] != -2 or os.environ.get("ALL25")]
        tr, s, w = research(tr, s0)   # full history: the 200d average must exist from the first trimmed day
        if os.environ.get("DDLOG"):   # research: worst drawdown episodes of the N=10 book vs SPY over the same window
            e = sim(tr, 10, .002, spy[s:], tp[s:], True, w=w)[3]
            d = e / e.cummax() - 1
            for _ in range(6):
                t = d.idxmin(); p = e[:t].idxmax(); up = e[t:] >= e[p]; end = up.idxmax() if up.any() else e.index[-1]
                print(f"DD {d[t]:5.0%}  peak {p.date()}  trough {t.date()}  recovered {end.date()}  SPY {spy[t] / spy[p] - 1:+4.0%}")
                d[p:end] = 0
        if os.environ.get("EQ"):   # research: save the N=10 book's daily equity for blending
            _dst = os.environ["EQ"]
            _tmp = str(_dst) + ".tmp"
            sim(tr, 10, .002, spy[s:], tp[s:], True, w=w)[3].rename("cb").to_csv(_tmp)
            os.replace(_tmp, _dst)
        raise SystemExit(print("GRID " + "  ".join(f"N={N} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (7, 10) for r in [sim(tr, N, .002, spy[s:], tp[s:], True, w=w)])))
    for x, tr in T.items():
        for N in (3, 5):
            r = [sim(tr, N, .002, spy, pk, rk) for pk in (False, True) for rk in (False, True)]
            print(f"{x:<24} {N:>2}  {r[0][0]:>4}  " + "   ".join(f"{c:5.1f}% {m:4.0f}%" for _, c, m in r))
    print("\ncurrent playbook on ST since 1999 (+20 / no stop / 21d, ranked, idle in SPY): CAGR / max DD, whole and 1999-2016")
    for lab, tr in (("all rules", T[list(EX)[-1]]), ("no RSI<25", [q for q in T[list(EX)[-1]] if q[2] != -2])):
        print(f"{lab:<10} " + "  ".join(f"N={N:<2} {a[1]:5.1f}% {a[2]:4.0f}% | {b[1]:5.1f}% {b[2]:4.0f}%" for N in (5, 7, 10)
              for a, b in [(sim(tr, N, .002, spy, True, True), sim([q for q in tr if q[0].year < 2017], N, .002, spy.loc[:"2016"], True, True))]))
        print(f"{lab:<10} cash idle " + "  ".join(f"N={N:<2} {a[1]:5.1f}% {a[2]:4.0f}% | {b[1]:5.1f}% {b[2]:4.0f}%" for N in (5, 7, 10)
              for a, b in [(sim(tr, N, .002, spy, False, True), sim([q for q in tr if q[0].year < 2017], N, .002, spy.loc[:"2016"], False, True))]))
    print(f"SPY        {100 * ((spy.iloc[-1] / spy.iloc[0]) ** (365.25 / (spy.index[-1] - spy.index[0]).days) - 1):.1f}% | "
          f"{100 * ((spy.loc[:'2016'].iloc[-1] / spy.iloc[0]) ** (365.25 / (pd.Timestamp('2016-12-31') - spy.index[0]).days) - 1):.1f}%")
    tr = [q for q in T[list(EX)[-1]] if q[2] != -2]
    s0 = px["SPY"].Close.dropna()   # full history, so the average exists from 1999 on
    for m in (100, 150, 200):
        tp = (1 + s0.pct_change().fillna(0) * (s0 > s0.rolling(m).mean()).shift().fillna(False)).cumprod().loc["1999":]   # SPY while above its m-day average, else cash
        print(f"no RSI<25, idle in SPY only above its {m}d " + "  ".join(f"N={N:<2} {a[1]:5.1f}% {a[2]:4.0f}% | {b[1]:5.1f}% {b[2]:4.0f}%" for N in (5, 7, 10, 15)
              for a, b in [(sim(tr, N, .002, spy, tp, True), sim([q for q in tr if q[0].year < 2017], N, .002, spy.loc[:"2016"], tp.loc[:"2016"], True))]))
