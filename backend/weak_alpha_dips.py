"""Alpha + timing: inside QQQ weak spells (below 200d or 10%+ off its high), does a dip/turn indicator on the stocks with
weak-market alpha (ORCL NKE TGT LOW IBM) beat buying them on any weak day? Signal on the first day the indicator fires
(edge), buy the next open, hold 21 or 42 days. Return and beta-adjusted alpha vs QQQ (beta from the prior 252 days).
Same comparison on the other 63 stocks: if only the core names gain, the indicator adds to their alpha.
Same 68 large caps, 1999+. No costs. Core 5 was picked in-sample (qqq_weak_who.py).
Run: deck-stack exec backend -- python weak_alpha_dips.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

from exits import cols, exits, table

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
CORE = "ORCL NKE TGT LOW IBM".split()
px = yf.download(ST + ["QQQ"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
q = px["QQQ"].Close.dropna()
weak = ((q < q.rolling(200).mean()) | (q / q.rolling(252, min_periods=1).max() - 1 <= -.1)).values
rq = q.pct_change()


def edge(x):  # first day of each run where x holds
    return x & ~np.r_[False, x[:-1]]


rows = []
for t in ST:
    d = px[t].reindex(q.index)
    o, h, l, c, C = d.Open.values, d.High.values, d.Low.values, d.Close.values, d.Close
    dc = C.diff()
    rsi2 = (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=.5).mean() / (-dc.clip(upper=0)).ewm(alpha=.5).mean())).values
    stoch = ((C - d.Low.rolling(5).min()) / (d.High.rolling(5).max() - d.Low.rolling(5).min()) * 100).values
    bb = ((C - C.rolling(20).mean()) / C.rolling(20).std()).values
    ma20, ma50 = C.rolling(20).mean().values, C.rolling(50).mean().values
    beta = (C.pct_change().rolling(252).cov(rq) / rq.rolling(252).var()).values
    sig = {"any weak day (every day)": np.ones(len(c), bool),
           "RSI(2) < 5": edge(rsi2 < 5), "Stochastic(5) < 5": edge(stoch < 5), "Bollinger z < -2": edge(bb < -2),
           "close crosses above 20d MA": edge(c > ma20), "close crosses above 50d MA": edge(c > ma50),
           "5-day low then up close": edge((c <= d.Low.rolling(5).min().values * 1.01) & (c > np.r_[np.nan, c[:-1]]))}
    for lab, s in sig.items():
        for i in np.flatnonzero(s & weak):
            if 252 <= i < len(c) - 43 and q.index[i].year >= 1999 and not np.isnan(o[i + 1]) and not np.isnan(beta[i]):
                r = {H: c[i + H] / o[i + 1] - 1 for H in (21, 42)}
                qr = {H: q.values[i + H] / px["QQQ"].Open.values[px["QQQ"].index.get_loc(q.index[i + 1])] - 1 for H in (21, 42)}
                rows.append((t in CORE, lab, q.index[i], *(r[H] * 100 for H in (21, 42)), *((r[H] - beta[i] * qr[H]) * 100 for H in (21, 42)), *exits(o, h, l, i, 42)))
e = pd.DataFrame(rows, columns=["core", "lab", "date", "r21", "r42", "a21", "a42"] + cols())
g = e.groupby(["lab", "core"], sort=False)
out = g.agg(n=("r42", "size"), r21=("r21", "mean"), r42=("r42", "mean"), win42=("r42", lambda x: (x > 0).mean() * 100),
            a21=("a21", "mean"), a42=("a42", "mean"), alpha_win42=("a42", lambda x: (x > 0).mean() * 100),
            a42_9912=("a42", lambda x: x[e.loc[x.index, "date"].dt.year < 2013].mean()),
            a42_1326=("a42", lambda x: x[e.loc[x.index, "date"].dt.year >= 2013].mean()))
print("inside QQQ weak spells: mean% by indicator; core = ORCL NKE TGT LOW IBM, other = the other 63")
print(out.rename(index={True: "core", False: "other"}, level=1).round(2).to_string())
print("\nexits within 42d: best high median %, % hitting each target before a -20% low")
print(table(e.assign(core=e.core.map({True: "core", False: "other"})), ["lab", "core"]).to_string())
