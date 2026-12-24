"""Per-stock patterns, checked out of sample. For each stock x pattern x context: split the stock's events at their median
date; find the stock's edge in the older half, check it holds in the newer half. Edge = excess return vs SPY minus the
pooled mean of all 68 stocks for the same pattern, context and half (does this stock behave differently from the average?).
Chance: a 1st-half edge (|t| > 1.5) keeps its sign in the 2nd half 50% of the time, and with |t| > 1 about 16%.
Events (close to close): pre-earnings run-up (10d before the last close before the report), RSI(2) < 2 above 200d (5d),
drawdown hits -15% (21d), 21d Sortino crosses above 63d with 63d < -2 (21d). Contexts at the event: drawdown >= 10% from
the 252d high or not, above or below the 200d average. Same 68 large caps, 1999+. No costs.
Run: deck-stack exec backend -- python per_stock_patterns.py
"""
import os
import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
CACHE = "dd_cache/.data"  # earnings dates cached by dd_signals.py
px = yf.download(ST + ["SPY"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
spy = px["SPY"].Close


def edge(x):  # first day of each run where x holds
    return x & ~np.r_[False, x[:-1]]


def sortino(r, n):
    return (r.rolling(n).mean() / np.sqrt((r.clip(upper=0) ** 2).rolling(n).mean()) * 252 ** .5).values


rows = []
for t in ST:
    d = px[t].dropna()
    c, ix = d.Close, d.index
    cv, s = c.values, spy.reindex(ix).values
    r, dc = c.pct_change(), c.diff()
    rsi2 = (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=.5).mean() / (-dc.clip(upper=0)).ewm(alpha=.5).mean())).values
    up = cv > c.rolling(200).mean().values
    dd = cv / c.rolling(252, min_periods=1).max().values - 1
    so, so21 = sortino(r, 63), sortino(r, 21)
    ev = {"RSI(2) < 2 above 200d, 5d": (np.flatnonzero(edge((rsi2 < 2) & up)), 5),
          "drawdown hits -15%, 21d": (np.flatnonzero(edge(dd <= -.15)), 21),
          "21d Sortino crosses 63d < -2, 21d": (np.flatnonzero(edge(so21 > so) & (so < -2)), 21)}
    ed = pd.read_pickle(f"{CACHE}/earn_{t}.pkl")
    # drivers known at the event: beat rate of the last 8 reports, 12m momentum vs SPY, 63d vol, annual EPS growth, E/P vs own 5y
    beat8 = np.full(len(ix), np.nan)
    if ed is not None:
        b = ed["Surprise(%)"].dropna()
        b = (b > 0).groupby(b.index.tz_localize(None).normalize()).last().sort_index().rolling(8).mean()
        beat8 = b.reindex(ix.union(b.index)).ffill().reindex(ix).values
    mom12 = cv / np.r_[np.full(252, np.nan), cv[:-252]] - s / np.r_[np.full(252, np.nan), s[:-252]]
    vol63 = (r.rolling(63).std() * 252 ** .5).values
    eps = pd.read_pickle(f"{CACHE}/eps_{t}.pkl")
    eps.index = pd.to_datetime(eps.index)
    spl = yf.Ticker(t).splits
    spl.index = spl.index.tz_localize(None)
    eps = pd.Series([v / spl[spl.index > f].prod() for f, v in eps.items()], eps.index + pd.Timedelta(days=1), dtype=float)
    on = lambda x: x.reindex(ix.union(x.index)).ffill().reindex(ix).values.astype(float)
    epsg = on(((eps - eps.shift(1)) / eps.shift(1).abs()).clip(-1, 1))
    ep = pd.Series(on(eps) / cv, ix)
    epgap = (ep - ep.rolling(1260, min_periods=1000).median()).values
    if ed is not None:
        # last close before the report: the day before if reported before noon, else the report day itself
        p = [ix.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") - 1
             for ts in ed[ed["Reported EPS"].notna()].index]
        ev["pre-earnings run-up, 10d"] = (np.array(p) - 10, 10)
    for pat, (I, H) in ev.items():
        for i in I:
            if 252 <= i < len(ix) - H and ix[i].year >= 1999:
                rows.append((t, pat, ix[i], (cv[i + H] / cv[i] - s[i + H] / s[i]) * 100, dd[i] <= -.1, up[i],
                             beat8[i], mom12[i], vol63[i], epsg[i], epgap[i]))
e = pd.DataFrame(rows, columns=["t", "pat", "date", "ex", "indd", "up", "beat8", "mom12", "vol63", "epsg", "epgap"])
_dst = f"{CACHE}/pattern_events.pkl"
_tmp = str(_dst) + ".tmp"
e.to_pickle(_tmp)  # read by pattern_regimes.py
os.replace(_tmp, _dst)
e["late"] = e.date > e.groupby(["t", "pat"]).date.transform("median")

ctx = {"all": e.indd | True, "in drawdown >=10%": e.indd, "not in drawdown": ~e.indd, "above 200d": e.up, "below 200d": ~e.up}
tstat = lambda x: x.mean() / x.std() * len(x) ** .5
res = []
for cn, m in ctx.items():
    q = e[m].copy()
    q["rel"] = q.ex - q.groupby(["pat", "late"]).ex.transform("mean")
    for (t, pat), g in q.groupby(["t", "pat"]):
        a, b = g[~g.late], g[g.late]
        if min(len(a), len(b)) >= 10:
            res.append((t, pat, cn, len(a), len(b), a.ex.mean(), b.ex.mean(), tstat(a.rel), tstat(b.rel)))
R = pd.DataFrame(res, columns=["t", "pat", "ctx", "n1", "n2", "ex1%", "ex2%", "t1", "t2"])
R["same"] = np.sign(R.t1) == np.sign(R.t2)
R["holds"] = R.same & (R.t2.abs() > 1)

print("1st-half edges (|t1| > 1.5): how many hold in the 2nd half vs chance (z > 2 = more than luck)")
print(f"{'pattern':<36}{'context':<20}{'tested':>7}{'edges':>6}{'same sign':>10}{'z':>6}{'|t2|>1':>8}{'z':>6}")
for (pat, cn), g in R.groupby(["pat", "ctx"], sort=False):
    s = g[g.t1.abs() > 1.5]
    n = len(s)
    z = lambda k, p: (k - n * p) / (n * p * (1 - p)) ** .5 if n else np.nan
    print(f"{pat:<36}{cn:<20}{len(g):>7}{n:>6}{s.same.sum():>10}{z(s.same.sum(), .5):>6.1f}{s.holds.sum():>8}{z(s.holds.sum(), .16):>6.1f}")

print("\nstock patterns that hold in both halves (|t1| > 1.5, same sign and |t2| > 1); ex% = mean excess vs SPY per trade")
print(R[(R.t1.abs() > 1.5) & R.holds].sort_values(["pat", "t1"]).drop(columns=["same", "holds"]).round(2).to_string(index=False))
print("\nMSFT, every pattern and context")
print(R[R.t == "MSFT"].drop(columns=["same", "holds"]).round(2).to_string(index=False))
