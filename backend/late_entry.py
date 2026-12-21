"""Late entry: buying k sessions after the RSI(2) < 5 signal instead of the next open (weak_combo.py rules: QQQ weak spell,
first RSI(2) < 5 day, sell at +15% or the close 41 sessions after entry). Per trade, not a portfolio. 'still down' = the
stock is still below the day-1 entry and RSI(2) still < 5 on the close before the late entry (the LLY case). vs QQQ = trade
return minus QQQ over the same days. Same 68 survivors, 1999+, no costs. Run: deck-stack exec backend -- python late_entry.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
px = yf.download(ST + ["QQQ"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
q = px["QQQ"].Close.dropna()
ix, qo, qc = q.index, px["QQQ"].Open.reindex(q.index).values, q.values
weak = ((q < q.rolling(200).mean()) | (q / q.rolling(252, min_periods=1).max() - 1 <= -.1)).values
TP, H = .15, 42


def trade(o, h, c, j):  # buy the open of day j; +TP target (fill at max(target, open)) or the close of day j + H - 1
    e = o[j]
    for d in range(j, j + H):
        if h[d] >= e * (1 + TP):
            return max(e * (1 + TP), o[d]) / e - 1, d
    return c[j + H - 1] / e - 1, j + H - 1


rows = []
for t in ST:
    d = px[t].reindex(ix)
    o, h, c = d.Open.values, d.High.values, d.Close.values
    dc = d.Close.diff()
    rsi = (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=.5).mean() / (-dc.clip(upper=0)).ewm(alpha=.5).mean())).values
    s = rsi < 5
    for i in np.flatnonzero(s & ~np.r_[False, s[:-1]] & weak):
        if 252 <= i < len(ix) - H - 6 and ix[i].year >= 1999 and not np.isnan(o[i + 1:i + 6]).any():
            for k in range(1, 6):
                r, x = trade(o, h, c, i + k)
                rows.append((t, ix[i].year, k, r * 100, (r - (qc[x] / qo[i + k] - 1)) * 100,
                             k == 1 or (c[i + k - 1] < o[i + 1] and rsi[i + k - 1] < 5)))
E = pd.DataFrame(rows, columns=["t", "year", "k", "ret", "vsQQQ", "still_down"])
f = {"n": ("ret", "size"), "mean": ("ret", "mean"), "median": ("ret", "median"), "win": ("ret", lambda x: (x > 0).mean() * 100),
     "hit+15": ("ret", lambda x: (x >= TP * 100 - 1e-9).mean() * 100), "vsQQQ": ("vsQQQ", "mean"),
     "vsQQQ 13+": ("vsQQQ", lambda x: x[E.loc[x.index, "year"] >= 2013].mean())}
print(f"entry k sessions after the signal (k=1 is the rule), all signals; +{TP:.0%} or {H} sessions:")
print(E.groupby("k").agg(**f).round(1).to_string())
print("\nonly where the stock is still below the day-1 entry with RSI(2) < 5 (k=1 = same signals, entered on time):")
L = E[E.still_down]
print(L.groupby("k").agg(**f).round(1).to_string())
print("\nsame signals, paired: late (k) vs on-time (k=1) return, signals that were still down at k:")
for k in range(2, 6):
    m = E[(E.k == k) & E.still_down]
    on = E[E.k == 1].set_index(["t", "year"]).ret  # pair by index position below
    p = E.loc[m.index - (k - 1), "ret"].values
    print(f"  k {k}: n {len(m):4}  late {m.ret.mean():+5.1f}  on time {p.mean():+5.1f}  late better {(m.ret.values > p).mean() * 100:3.0f}%")
