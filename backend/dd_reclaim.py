"""The best +20-40% setup so far: a crashed large cap that turns back up. Which version, which exit, still working lately?
Signals (first day the trigger fires while the stock is <= -30/-40/-50% off its 252d high): close back above the 20d,
50d or 200d average; RSI(14) crosses back above 30; RSI(14) first below 30. Split: own crash (QQQ > -15% off its high)
vs market crash. Buy the next open. Exits within 42d (best high, targets before a -20% low) and realized brackets.
Same 68 large caps (today's survivors: crashed names that died are missing), 1999+, no costs.
Run: deck-stack exec backend -- python dd_reclaim.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

from exits import bracket, cols, exits, table

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
H = 42
BR = [(.2, -.2), (.3, -.2), (.4, -.2), (.3, -.15), (9, -9)]  # (9, -9) = plain 42d hold
px = yf.download(ST + ["QQQ"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
q = px["QQQ"].Close.dropna()
qdd = q / q.rolling(252, min_periods=1).max() - 1


def edge(x):
    return x & ~np.r_[False, x[:-1]]


rows, now = [], []
for t in ST:
    d = px[t].dropna()
    o, h, l, c, C, n = d.Open.values, d.High.values, d.Low.values, d.Close.values, d.Close, len(d)
    dd = c / C.rolling(252, min_periods=1).max().values - 1
    dc = C.diff()
    rsi = (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=1 / 14).mean() / (-dc.clip(upper=0)).ewm(alpha=1 / 14).mean())).values
    trig = {f"reclaims {k}d MA": edge(c > C.rolling(k).mean().values) for k in (20, 50, 200)}
    trig |= {"RSI(14) crosses above 30": edge(rsi > 30) & (np.r_[np.nan, rsi[:-1]] < 30), "RSI(14) first < 30": edge(rsi < 30)}
    qv = qdd.reindex(d.index).values   # QQQ starts 1999-03: no QQQ data -> unknown, not "market"
    own = np.where(np.isnan(qv), None, qv > -.15)
    for lvl in (.3, .4, .5):
        for tl, s in trig.items():
            for i in np.flatnonzero(s & (dd <= -lvl)):
                if i >= n - 10:
                    now.append((d.index[i].date(), t, f"-{lvl:.0%} {tl}", f"{dd[i]:.0%}"))
                if 252 <= i < n - H - 1 and d.index[i].year >= 1999:
                    rows.append((t, f"-{lvl:.0%}", tl, own[i], d.index[i].year, *exits(o, h, l, i, H),
                                 *(bracket(o, h, l, c, i, H, *b) * 100 for b in BR)))
bc = [f"{tp:+.0%}/{sl:.0%}" if tp < 9 else "hold 42d" for tp, sl in BR]
r = pd.DataFrame(rows, columns=["t", "dd", "trig", "own", "yr"] + cols() + bc)
r["crash"] = r.own.map({True: "own", False: "market"}).fillna("no QQQ")

print("exits within 42d: best high median %, % hitting each target before a -20% low")
print(table(r, ["dd", "trig"]).to_string())
print("\nrealized mean % per trade by exit (target/stop, else close at 42d); win% of +30/-20 in last column")
g = r.groupby(["dd", "trig"], sort=False)
print(pd.concat([g[bc].mean(), g[bc[1]].apply(lambda x: (x > 0).mean() * 100).rename("win% +30/-20")], axis=1).round(1).to_string())
print("\nown vs market crash, -40%: targets and +30/-20 mean")
x = r[r.dd == "-40%"]
print(pd.concat([table(x, ["trig", "crash"]), x.groupby(["trig", "crash"], sort=False)[bc[1]].mean().round(1)], axis=1).to_string())
print("\nby period, -40%: +20% hit rate and +30/-20 mean (n)")
x = x.assign(per=pd.cut(x.yr, [1998, 2005, 2012, 2019, 2026], labels=["99-05", "06-12", "13-19", "20-26"]))
print(x.groupby(["trig", "per"], observed=True).agg(n=("+20%", "size"), hit20=("+20%", "mean"), br=(bc[1], "mean")).round(1).unstack().to_string())
print("\nfiring in the last 10 trading days (date, stock, signal, drawdown)")
for z in sorted(now, reverse=True):
    print("  ", *z)
