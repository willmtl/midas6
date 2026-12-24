"""Sell when the rolling 63d Sortino falls from its peak? Signal: the 63d Sortino's max over the last 21 days was >= PEAK
and today it is at least DROP below that max (first day). Next 21d / 63d return vs SPY after the signal, vs every day.
MSFT and all 68 large caps, 1999+. Negative excess after the signal = selling (or trimming) helped.
Run: deck-stack exec backend -- python sortino_peak_sell.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
px = yf.download(ST + ["SPY"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
spy = px["SPY"].Close
rows = []
for t in ST:
    c = px[t].Close.dropna()
    r, s = c.pct_change(), spy.reindex(c.index)
    so = r.rolling(63).mean() / np.sqrt((r.clip(upper=0) ** 2).rolling(63).mean()) * 252 ** .5
    pk = so.rolling(21).max()
    for H in (21, 63):
        fx = ((c.shift(-H - 1) / c.shift(-1) - s.shift(-H - 1) / s.shift(-1)) * 100).values   # signal at close t -> enter next session
        for PEAK, DROP in [(3, 1), (3, 2), (4, 2), (5, 3)]:
            on = ((pk >= PEAK) & (so <= pk - DROP)).values
            sig = on & ~np.r_[False, on[:-1]]
            ok = (c.index.year >= 1999) & ~np.isnan(fx)
            rows += [(t, H, f"peak >= {PEAK}, down {DROP}", x) for x in fx[sig & ok]]
            if PEAK == 3 and DROP == 1:
                rows += [(t, H, "every day", x) for x in fx[ok][::5]]
d = pd.DataFrame(rows, columns=["t", "H", "rule", "ex"])
f = lambda q: q.ex.agg(n="size", mean="mean", med="median", up_pct=lambda x: (x > 0).mean() * 100).round(2)
for lab, q in [("MSFT", d[d.t == "MSFT"]), ("all 68", d)]:
    print(f"\n{lab}: excess vs SPY% after the signal")
    print(q.groupby(["H", "rule"]).apply(f).to_string())
