"""ORCL is ~50% off its high while QQQ is only ~10% off: a stock-specific crash, not a market one.
History: first day each of the 68 stocks hits -40% / -50% from its 252d high, split by QQQ's drawdown that day
(QQQ > -15% = mostly the stock's own crash). Forward return from the next open at 21, 42, 126, 252 days.
Then ORCL now: drawdown, RSI(2), vs 50d/200d, 63d vol, and its own -40%+ history.
Run: deck-stack exec backend -- python orcl_now.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
px = yf.download(ST + ["QQQ"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
q = px["QQQ"].Close.dropna()
qdd = q / q.rolling(252, min_periods=1).max() - 1
rows = []
for t in ST:
    d = px[t].dropna()
    c, o = d.Close, d.Open
    dd = c / c.rolling(252, min_periods=1).max() - 1
    for lvl in (-.4, -.5):
        hit = (dd <= lvl) & ~(dd <= lvl).shift(1, fill_value=False) & ((dd > lvl).astype(int).rolling(126).sum() == 126).shift(1, fill_value=False)
        for i in np.flatnonzero(hit.values):  # first hit after 6 months without one
            if d.index[i].year >= 1999 and i + 1 < len(d):
                f = {k: (c.iloc[i + k] / o.iloc[i + 1] - 1) * 100 if i + k < len(d) else np.nan for k in (21, 42, 126, 252)}
                rows.append((t, lvl, d.index[i].date(), qdd.get(d.index[i], np.nan) > -.15, *f.values()))
r = pd.DataFrame(rows, columns=["t", "drop", "date", "own crash", "21d", "42d", "126d", "252d"])
for (lvl, own), g in r.groupby(["drop", "own crash"]):
    x = g[["21d", "42d", "126d", "252d"]]
    print(f"\ndrop {lvl:.0%}, {'stock-specific (QQQ > -15%)' if own else 'market crash (QQQ <= -15%)'}: n {len(g)}, stocks {g.t.nunique()}")
    print(pd.DataFrame({"mean": x.mean(), "median": x.median(), "up%": (x > 0).mean() * 100, ">=+20%": (x >= 20).mean() * 100,
                        "<=-20%": (x <= -20).mean() * 100}).round(1).T.to_string())
print("\nstock-specific -40% events, each (21d, 126d, 252d %)")
print(r[(r["drop"] == -.4) & r["own crash"]].sort_values("date").round(0).to_string(index=False))

d = px["ORCL"].dropna()
c, dc = d.Close, d.Close.diff()
rsi2 = 100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=.5).mean() / (-dc.clip(upper=0)).ewm(alpha=.5).mean())
print(f"\nORCL now {d.index[-1].date()}: {c.iloc[-1]:.2f}, drawdown {(c.iloc[-1] / c.tail(252).max() - 1) * 100:.1f}%, "
      f"RSI(2) {rsi2.iloc[-1]:.0f}, vs 50d {(c.iloc[-1] / c.tail(50).mean() - 1) * 100:+.1f}%, vs 200d {(c.iloc[-1] / c.tail(200).mean() - 1) * 100:+.1f}%, "
      f"63d vol {c.pct_change().tail(63).std() * 252 ** .5 * 100:.0f}%, QQQ drawdown {qdd.iloc[-1] * 100:.1f}%, "
      f"ORCL 21d {(c.iloc[-1] / c.iloc[-22] - 1) * 100:+.1f}%, 5d {(c.iloc[-1] / c.iloc[-6] - 1) * 100:+.1f}%")
