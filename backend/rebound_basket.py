"""Rebound basket as a trade: buy a basket when QQQ turns weak, hold 42 trading days (next open to close), one trade at a time.
Rules: QQQ first close below its 200d after 20+ days above; QQQ first close 10%+ off its 252d high after 20+ days not;
day 20 of a below-200d spell (the spell is known to last). Baskets: the 5 found by qqq_weak_who.py (in-sample: picked
with these same spells), + META AVGO, and an honest one: top 5 by mean beta-adjusted alpha over this rule's earlier
trades only (>= 4). Stop: a stock exits at the first close 10% under its entry. Same 68 large caps. No costs.
Run: deck-stack exec backend -- python rebound_basket.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

from exits import cols, exits, table

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
CORE = "ORCL NKE TGT LOW IBM".split()
SEC = "XLK XLF XLE XLV XLY XLP XLI XLU XLB".split()  # sector ETFs, since Dec 1998
H = 42
px = yf.download(ST + ["QQQ", "SPY"] + SEC, start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
q = px["QQQ"].Close.dropna()
C = pd.DataFrame({t: px[t].Close.reindex(q.index) for t in ST + ["QQQ", "SPY"] + SEC})
O = pd.DataFrame({t: px[t].Open.reindex(q.index) for t in ST + ["QQQ", "SPY"] + SEC})
HI = pd.DataFrame({t: px[t].High.reindex(q.index) for t in ST + ["QQQ", "SPY"] + SEC})
LO = pd.DataFrame({t: px[t].Low.reindex(q.index) for t in ST + ["QQQ", "SPY"] + SEC})
R = C.pct_change()
ex = []
beta = pd.DataFrame({t: R[t].rolling(252).cov(R.QQQ) / R.QQQ.rolling(252).var() for t in ST})
fresh = lambda m: m & (m.astype(int).shift(1).rolling(20).sum() == 0)
rules = {}
for x in ("QQQ", "SPY"):
    below, off = C[x] < C[x].rolling(200).mean(), C[x] / C[x].rolling(252, min_periods=1).max() - 1 <= -.1
    rules |= {f"{x} first close below 200d": fresh(below), f"{x} first close 10%+ off high": fresh(off),
              f"day 20 of {x} below 200d": below & (below.groupby((below != below.shift()).cumsum()).cumsum() == 20)}


def leg(t, i, stop):  # return and worst point of one stock over the hold
    p = C[t].values[i + 1:i + H + 1] / O[t].values[i + 1] - 1
    k = np.flatnonzero(p <= -.1) if stop else []
    return (p[k[0]], p[:k[0] + 1].min()) if len(k) else (p[-1], p.min())


def basket(ts, i, stop=False):
    x = np.array([leg(t, i, stop) for t in ts if not np.isnan(O[t].values[i + 1]) and not np.isnan(C[t].values[i + H])])
    return x[:, 0].mean() * 100, x[:, 1].min() * 100 if stop else np.mean(x[:, 1]) * 100


for lab, m in rules.items():
    sig, nxt = [], 0
    for i in np.flatnonzero(m.values):
        if i >= nxt and i >= 252 and q.index[i].year >= 1999 and i + H + 1 < len(q):
            sig.append(i); nxt = i + H + 1
    rows, hist = [], []
    for i in sig:
        qr = basket(["QQQ"], i)[0]
        a = {t: basket([t], i)[0] - beta[t].iloc[i] * qr for t in ST if not np.isnan(beta[t].iloc[i]) and not np.isnan(C[t].values[i + H])}
        past = pd.DataFrame(hist)
        pick = list(past.mean()[past.count() >= 4].nlargest(5).index) if len(past) >= 4 else []
        hist.append(a)
        rows.append({"date": q.index[i].date(), "QQQ": qr, "all 68": basket(ST, i)[0], "core 5": basket(CORE, i)[0],
                     "core 5 stop": basket(CORE, i, True)[0], "core 5 avg worst": basket(CORE, i)[1],
                     "core+META+AVGO": basket(CORE + ["META", "AVGO"], i)[0],
                     "past-picked 5": basket(pick, i)[0] if pick else np.nan, "SPY": basket(["SPY"], i)[0],
                     **{e: basket([e], i)[0] if not np.isnan(O[e].values[i + 1]) else np.nan for e in SEC}, "picked": " ".join(pick)})
    ex += [(lab, who, *exits(O[t].values, HI[t].values, LO[t].values, i, H)) for i in sig
           for who, ts in (("QQQ", ["QQQ"]), ("SPY", ["SPY"]), ("core 5", CORE), ("all 68", ST), ("XLB XLE XLI", ["XLB", "XLE", "XLI"]))
           for t in ts if not np.isnan(O[t].values[i + 1])]
    d = pd.DataFrame(rows)
    num = d.drop(columns=["date", "picked"])
    print(f"\n{lab}: {len(d)} trades; last signal {q.index[np.flatnonzero(m.values)[-1]].date()}")
    print(pd.DataFrame({"mean%": num.mean(), "median%": num.median(), "win%": (num > 0).mean() * 100,
                        "worst%": num.min(), "beat QQQ%": num.gt(d.QQQ, axis=0).mean() * 100, "n": num.count()}).round(1).to_string())
    print(d[["date", "QQQ", "SPY", "core 5", "core 5 stop", "past-picked 5", "picked"]].round(1).to_string(index=False))
print("\nexits within 42d, per stock: best high median %, % hitting each target before a -20% low")
print(table(pd.DataFrame(ex, columns=["rule", "who"] + cols()), ["rule", "who"]).to_string())
