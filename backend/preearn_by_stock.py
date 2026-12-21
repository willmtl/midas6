"""Does the pre-earnings run-up repeat in the same stocks? Run-up = close the day before the report vs the close K days
earlier, minus SPY over the same days. Out of sample: at each report, the stock's mean run-up over its previous
8 reports (known before entry) ranks it into terciles among the same calendar quarter's reports; look at the next run-up by tercile.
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
    pct = q.groupby(q.date.dt.to_period("Q")).past.rank(pct=True)   # same-quarter cross-section: no future cut-points
    q["terc"] = pd.cut(pct, [0, 1 / 3, 2 / 3, 1], labels=["low past run-up", "mid", "high past run-up"])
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

# when does it start: mean daily excess vs SPY on each day before the report, cumulated from day -30
RUN = "MSFT NVDA AVGO V DIS MA ORCL JPM CAT".split()  # the consistent run-up stocks from the table above
path = []
for t in ST:
    ed = pd.read_pickle(f"{CACHE}/earn_{t}.pkl")
    if ed is None:
        continue
    c = px[t].Close.dropna()
    ex = (c.pct_change() - spy.reindex(c.index).pct_change()) * 100
    for ts in ed[ed["Reported EPS"].notna()].index:
        p = c.index.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") - 1
        if p >= 31 and p + 1 < len(c):
            path += [(t, k, ex.iloc[p + 1 + k]) for k in range(-30, 1)]  # k=-1: last close before the report, k=0: reaction day
d = pd.DataFrame(path, columns=["t", "k", "ex"])
out = pd.DataFrame({g: d[d.t.isin(ts)].groupby("k").ex.mean() for g, ts in
                    [("all 68", ST), ("9 run-up stocks", RUN), ("MSFT", ["MSFT"])]})
print("\ncumulative excess vs SPY% from day -30 (day 0 = reaction day)")
print(pd.concat([out.cumsum().add_suffix(" cum"), out.add_suffix(" day")], axis=1).round(2).to_string())

# tradable? pick stocks with only past reports: expanding t-stat of the K=10 run-up over all prior reports (>= 20)
q = r[r.K == 10].copy()
g = q.groupby("t").ex
q["tpast"] = g.transform(lambda x: x.shift(1).expanding(20).mean() / x.shift(1).expanding(20).std() * x.shift(1).expanding(20).count() ** .5)
print("\nK=10, next run-up by the stock's past t-stat (all prior reports, >= 20), excess vs SPY%")
for lab, m in [("past t > 2", q.tpast > 2), ("past t 0..2", q.tpast.between(0, 2)), ("past t < 0", q.tpast < 0)]:
    x = q[m]
    print(f"{lab:<14}n {len(x):5}  mean {x.ex.mean():5.2f}  med {x.ex.median():5.2f}  win {(x.ex > 0).mean() * 100:3.0f}%  "
          f"since 2015 {x[x.date.dt.year >= 2015].ex.mean():5.2f} (n {(x.date.dt.year >= 2015).sum()})  stocks {x.t.nunique()}")
