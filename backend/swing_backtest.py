"""Backtest of swing_scanner.py's BUY rules on full yfinance history: every signal, buy the next open, 21 sessions.
best = best intraday high (%), +10/+20 = hit before -20%, trade = realized bracket (+10%, +20% from -40% or more; stop -20%; else day-21 close)."""
import numpy as np, pandas as pd, yfinance as yf
from exits import exits, bracket
from swing_scanner import ST, scan

px = yf.download(ST + ["SPY", "QQQ"], period="max", auto_adjust=True, progress=False, group_by="ticker")
out = []
for t in ST + ["SPY", "QQQ"]:
    b = px[t].dropna()
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    for d, _, k, dd, *_ in scan(t, b.Close, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if i + 22 > len(b):
            continue
        best, g1, g2 = exits(o, h, l, i, 21, tg=(.1, .2))
        out.append((k, d.year, best, g1, g2, 100 * bracket(o, h, l, c, i, 21, .2 if dd <= -.4 else .1, -.2)))
o = pd.DataFrame(out, columns=["rule", "year", "best", "g10", "g20", "trade"])
agg = dict(n=("best", "size"), best=("best", "median"), g10=("g10", "mean"), g20=("g20", "mean"), trade=("trade", "mean"),
           worst=("trade", "min"), win=("trade", lambda x: 100 * (x > 0).mean()))
pd.set_option("display.width", 200)
print(o.groupby("rule").agg(**agg).round(1).to_string())
print("\nsince 1999 (research window)\n" + o[o.year >= 1999].groupby("rule").agg(**agg).round(1).to_string())
