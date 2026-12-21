"""Beta-adjusted alpha as an event, not an average: on the first day a stock's trailing 10d / 21d alpha vs QQQ (beta from
the prior 252 days) is extreme for that stock (z <= -2.5 or >= +2.5, scaled by its own prior 252d alpha volatility),
buy the next open; return and alpha after 21 / 42 days. All days vs inside QQQ weak spells (below 200d or 10%+ off high).
Same 68 survivors, 1999+, no costs; earnings gaps not removed. Run: deck-stack exec backend -- python alpha_events.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
px = yf.download(ST + ["QQQ"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
q = px["QQQ"].Close.dropna()
ix, rq, qo = q.index, q.pct_change(), px["QQQ"].Open.reindex(q.index).values
weak = ((q < q.rolling(200).mean()) | (q / q.rolling(252, min_periods=1).max() - 1 <= -.1)).values
D = {t: px[t].reindex(ix) for t in ST}

rows = []
for t in ST:
    o, c = D[t].Open, D[t].Close
    r = c.pct_change()
    b = (r.rolling(252).cov(rq) / rq.rolling(252).var()).shift(1)
    a = r - b * rq  # daily alpha
    sd = a.rolling(252).std().shift(1)
    for n in (10, 21):
        z = (a.rolling(n).sum() / (sd * n ** .5)).values
        for side, s in (("alpha z <= -2.5", z <= -2.5), ("alpha z >= +2.5", z >= 2.5)):
            for i in np.flatnonzero(s & ~np.r_[False, s[:-1]]):
                if 252 <= i < len(ix) - 43 and ix[i].year >= 1999 and not np.isnan(o.values[i + 1]):
                    e, qe = o.values[i + 1], qo[i + 1]
                    rr = {H: c.values[i + H] / e - 1 for H in (21, 42)}
                    rows.append((f"{n}d {side}", weak[i], ix[i].year, t, *(rr[H] * 100 for H in (21, 42)),
                                 *((rr[H] - b.values[i] * (q.values[i + H] / qe - 1)) * 100 for H in (21, 42))))
E = pd.DataFrame(rows, columns=["event", "weak", "year", "t", "r21", "r42", "a21", "a42"])
f = {"n": ("r42", "size"), "r21": ("r21", "mean"), "r42": ("r42", "mean"), "win42": ("r42", lambda x: (x > 0).mean() * 100),
     "a21": ("a21", "mean"), "a42": ("a42", "mean"), "a42 med": ("a42", "median"),
     "a42 99-12": ("a42", lambda x: x[E.loc[x.index, "year"] < 2013].mean()), "a42 13-26": ("a42", lambda x: x[E.loc[x.index, "year"] >= 2013].mean())}
print("all days:")
print(E.groupby("event").agg(**f).round(1).to_string())
print("\nQQQ weak spells only:")
print(E[E.weak].groupby("event").agg(**f).round(1).to_string())
print("\nby stock, 21d alpha z <= -2.5 in weak spells, n >= 4 (a42 mean):")
w = E[E.weak & (E.event == "21d alpha z <= -2.5")].groupby("t").a42.agg(["size", "mean"])
print(w[w["size"] >= 4].sort_values("mean").round(1).T.to_string())
