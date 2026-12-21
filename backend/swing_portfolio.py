"""Portfolio of swing_scanner.py's stock BUY signals since 1999: at most N positions, each 1/N of equity at entry, one per ticker,
signals beyond N skipped; cost per round trip. Closed-trade equity (open losses unseen, so drawdown is understated)."""
import numpy as np, pandas as pd, yfinance as yf
from exits import bracket, days
from swing_scanner import ST, scan

px = yf.download(ST + ["SPY"], start="1998-01-01", auto_adjust=True, progress=False, group_by="ticker")
EX = {"old: +10/+20, -20 stop": lambda dd: (.2 if dd <= -.4 else .1, -.2), "new: +20, no stop": lambda dd: (.2, -9)}
T = {x: [] for x in EX}
spy = px["SPY"].Close.loc["1999":]
for t in ST:
    b = px[t].dropna()
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    for d, _, k, dd, *_ in scan(t, b.Close, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= 1999 and i + 22 <= len(b):
            for x, f in EX.items():
                tp, sl = f(dd)
                T[x].append((b.index[i + 1], b.index[i + days(o, h, l, i, 21, tp, sl)], t, bracket(o, h, l, c, i, 21, tp, sl)))


def sim(tr, N, cost, park=False):
    """park: idle cash sits in SPY (cash counted in SPY units, valued at the day's close)"""
    P = (lambda d: spy.asof(d)) if park else (lambda d: 1.)
    cash, op, eq, n = 1. / P(pd.Timestamp("1999-01-04")), [], [], 0
    for a, z, t, r in sorted(tr):
        for p in sorted(q for q in op if q[0] < a):
            op.remove(p); cash += p[1] * (1 + p[3] - cost) / P(p[0]); eq.append((p[0], cash * P(p[0]) + sum(q[1] for q in op)))
        if len(op) < N and t not in {q[2] for q in op}:
            s = min(cash * P(a), (cash * P(a) + sum(q[1] for q in op)) / N); cash -= s / P(a); op.append((z, s, t, r)); n += 1
    for p in sorted(op):
        op.remove(p); cash += p[1] * (1 + p[3] - cost) / P(p[0]); eq.append((p[0], cash * P(p[0]) + sum(q[1] for q in op)))
    e = pd.Series([v for _, v in eq], [d for d, _ in eq])
    y = (e.index[-1] - pd.Timestamp("1999-01-01")).days / 365.25
    return n, 100 * (e.iloc[-1] ** (1 / y) - 1), 100 * (e / e.cummax() - 1).min()


print(f"SPY buy & hold 1999+: CAGR {100 * ((spy.iloc[-1] / spy.iloc[0]) ** (365.25 / (spy.index[-1] - spy.index[0]).days) - 1):.1f}%  max DD {100 * (spy / spy.cummax() - 1).min():.0f}%")
print("exit                     N  cost  trades     CAGR  maxDD(closed)")
for x, tr in T.items():
    for N in (3, 5, 10):
        for cost in (0, .002, .005):
            print(f"{x:<24} {N:>2} {cost:5.1%}  {len(tr):>4}/{sim(tr, N, cost)[0]:<4} {sim(tr, N, cost)[1]:5.1f}% {sim(tr, N, cost)[2]:5.0f}%"
                  f"   idle cash in SPY: {sim(tr, N, cost, True)[1]:5.1f}% {sim(tr, N, cost, True)[2]:5.0f}%")
