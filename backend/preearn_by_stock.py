"""Does the pre-earnings run-up repeat in the same stocks? Run-up = close the day before the report vs the close K days
earlier, minus SPY over the same days. Out of sample: at each report, the stock's mean run-up over its previous
8 reports (known before entry) ranks it into terciles across all reports; look at the next run-up by tercile.
Then each stock's history. Earnings dates: yfinance, cached by dd_signals.py (~100 last reports per stock).
Same 68 large caps. No costs.
Run: deck-stack exec backend -- python preearn_by_stock.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
CACHE = "dd_cache/.data"
px = yf.download(ST + ["SPY"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
spy = px["SPY"].Close

rows = []
for t in ST:
    ed = pd.read_pickle(f"{CACHE}/earn_{t}.pkl")
    if ed is None:
        continue
    ed = ed[ed["Reported EPS"].notna()]
    c = px[t].Close.dropna()
    s = spy.reindex(c.index).values
    for ts in ed.index:
        # last close before the report: the day before if reported before noon, else the report day itself
        p = c.index.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") - 1
        for K in (5, 10):
            if p - K >= 0:
                rows.append((t, c.index[p], K, (c.iloc[p] / c.iloc[p - K] - s[p] / s[p - K]) * 100))
r = pd.DataFrame(rows, columns=["t", "date", "K", "ex"]).sort_values(["K", "t", "date"])
r["past"] = r.groupby(["K", "t"]).ex.transform(lambda x: x.shift(1).rolling(8).mean())
r["pastwin"] = r.groupby(["K", "t"]).ex.transform(lambda x: (x.shift(1) > 0).rolling(8).mean())

for K in (5, 10):
    q = r[(r.K == K) & r.past.notna()].copy()
    q["terc"] = pd.qcut(q.past, 3, labels=["low past run-up", "mid", "high past run-up"])
    print(f"\nK={K}d before the report, excess vs SPY%. All reports: mean {r[r.K == K].ex.mean():.2f}, "
          f"win {(r[r.K == K].ex > 0).mean() * 100:.0f}%, n {(r.K == K).sum()}")
    print(q.groupby("terc", observed=True).ex.agg(n="size", mean="mean", med="median", win=lambda x: (x > 0).mean() * 100).round(2).to_string())
    q["won"] = q.pastwin.map(lambda w: f"won {w * 8:.0f}/8 before")
    print(q[q.pastwin >= .75].groupby("won").ex.agg(n="size", mean="mean", win=lambda x: (x > 0).mean() * 100).round(2).to_string())
    # same split, first half of each stock's history vs second half: does a stock's run-up persist?
    h = r[r.K == K].copy()
    h["half"] = h.groupby("t").date.transform(lambda d: d >= d.median())
    g = h.groupby(["t", "half"]).ex.mean().unstack()
    print(f"per stock, mean run-up 1st half vs 2nd half of reports: corr {g[False].corr(g[True]):.2f}")
    if K == 10:
        a = h.groupby("t").ex.agg(n="size", mean="mean", win=lambda x: (x > 0).mean() * 100,
                                  t_stat=lambda x: x.mean() / x.std() * len(x) ** .5)
        a = a.join(g.rename(columns={False: "1st half", True: "2nd half"})).sort_values("t_stat", ascending=False)
        print("\nper stock, K=10 (top and bottom 10 by t-stat)")
        print(pd.concat([a.head(10), a.tail(10)]).round(2).to_string())
