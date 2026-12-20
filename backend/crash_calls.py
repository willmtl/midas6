"""Long-dated calls after a crash: when a stock first falls 20%, 30% or 50% from its 252d high, buy a 1-year call
(at the money, or 10% out of the money) at the close. Value it at 42, 126 and 252 trading days later.
No option price history here: priced with Black-Scholes, implied vol = realized 63d vol x 1.15 (real IV after a crash
is usually higher than that, so real calls cost more than modeled), rate 3%, no dividends, no spread. Events of one
stock and level at least 126 days apart. Stock return over the same days for comparison.
Run: deck-stack exec backend -- python crash_calls.py
"""
from math import erf

import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
FOCUS = "ORCL NKE TGT LOW IBM META AVGO MSFT".split()
RATE, IVX = .03, 1.15
N = np.vectorize(lambda x: .5 * (1 + erf(x / 2 ** .5)))
px = yf.download(ST, start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")


def call(S, K, T, v):
    if T <= 0:
        return max(S - K, 0.)
    d1 = (np.log(S / K) + (RATE + v * v / 2) * T) / (v * T ** .5)
    return float(S * N(d1) - K * np.exp(-RATE * T) * N(d1 - v * T ** .5))


rows = []
for t in ST:
    c = px[t].Close.dropna()
    dd = (c / c.rolling(252, min_periods=1).max() - 1).values
    vol = (c.pct_change().rolling(63).std() * 252 ** .5 * IVX).values
    cv = c.values
    for lvl in (.2, .3, .5):
        hit, last = (dd <= -lvl) & ~np.r_[False, dd[:-1] <= -lvl], -999
        for i in np.flatnonzero(hit):
            if i - last < 126 or i < 252 or c.index[i].year < 1999 or i + 252 >= len(c):
                continue
            last = i
            for otm in (1., 1.1):
                K = cv[i] * otm
                c0 = call(cv[i], K, 1., vol[i])
                for h in (42, 126, 252):
                    rows.append((t, lvl, otm, c.index[i].date(), h, (call(cv[i + h], K, 1 - h / 252, vol[i + h]) / c0 - 1) * 100,
                                 (cv[i + h] / cv[i] - 1) * 100, vol[i] * 100))
r = pd.DataFrame(rows, columns=["t", "drop", "strike", "date", "hold", "call%", "stock%", "iv"])
agg = dict(n=("call%", "size"), call_mean=("call%", "mean"), call_med=("call%", "median"), call_win=("call%", lambda x: (x > 0).mean() * 100),
           double=("call%", lambda x: (x >= 100).mean() * 100), lose_half=("call%", lambda x: (x <= -50).mean() * 100),
           stock_mean=("stock%", "mean"), stock_win=("stock%", lambda x: (x > 0).mean() * 100))
for who, x in [("all 68", r), ("focus 8: " + " ".join(FOCUS), r[r.t.isin(FOCUS)])]:
    print(f"\n{who}: call return % by drop level, strike (1.0 = at the money) and hold (trading days)")
    print(x.groupby(["drop", "strike", "hold"]).agg(**agg).round(0).to_string())
print("\nper stock, at the money, hold 126d: mean call% (n) by drop level")
p = r[(r.strike == 1) & (r.hold == 126)]
print(p.pivot_table("call%", "t", "drop", aggfunc=lambda x: f"{x.mean():.0f} ({len(x)})").loc[FOCUS].to_string())
print("\nORCL every event, at the money")
print(r[(r.t == "ORCL") & (r.strike == 1)].pivot_table(["call%", "stock%"], ["drop", "date", "iv"], "hold").round(0).to_string())
