"""Buy at -15%/-25% from the 52w high: does it matter whether the drop came from the market (beta x SPY)
or from the stock itself? Drop since the 252d high is split into beta * SPY move (market) and the rest (stock-specific).
Beta: 252d daily regression vs SPY, known at the episode start. Buy next open, hold 126d.
alpha = stock return - beta * SPY return over the same hold.
Run: deck-stack exec backend -- python dd_beta_split.py
"""
import numpy as np
import pandas as pd
import yfinance as yf
from ha_crash_rebound_universe import TICKERS

HOLD = 126
STOCKS = [t for t in TICKERS if t not in ("SPY", "QQQ")]
px = yf.download(STOCKS + ["SPY"], start="1989-01-01", auto_adjust=True, progress=False, group_by="ticker")
spy = px["SPY"].Close.dropna()

rows = []
for t in STOCKS:
    d = px[t].dropna()
    d = d[d.index.isin(spy.index)]
    if len(d) < 400:
        continue
    o, c, m = d.Open.values, d.Close.values, spy.reindex(d.index).values
    mo = px["SPY"].Open.reindex(d.index).values
    rs, rm = d.Close.pct_change(), pd.Series(m, d.index).pct_change()
    beta = (rs.rolling(252).cov(rm) / rm.rolling(252).var()).values
    hi = d.Close.rolling(252, min_periods=1).max()
    hidx = d.Close.rolling(252, min_periods=1).apply(np.argmax, raw=True).values  # offset of the high in the window
    dd = (d.Close / hi - 1).values
    for X in (.15, .25):
        armed = True
        for s in range(260, len(d) - HOLD - 1):
            if dd[s] == 0:
                armed = True
            if not (armed and dd[s] <= -X) or np.isnan(beta[s]):
                continue
            armed = False
            h = s - (min(s, 251) - int(hidx[s]))  # index of the 252d high
            mkt = beta[s] * (m[s] / m[h] - 1)  # part of the drop explained by the market
            ret = c[s + HOLD] / o[s + 1] - 1
            mret = m[s + HOLD] / mo[s + 1] - 1  # SPY over the same next-open -> close hold as the stock
            rows.append((X, t, d.index[s].year, beta[s], dd[s], mkt, m[s] / spy[:d.index[s]].tail(252).max() - 1,
                         ret, ret - beta[s] * mret))

r = pd.DataFrame(rows, columns=["X", "t", "yr", "beta", "dd", "mkt", "spy_dd", "ret", "alpha"])
r["share"] = (r.mkt / r.dd).clip(-1, 2)  # share of the drop explained by beta x SPY


def summ(x):
    return pd.Series({"n": len(x), "mean%": x.ret.mean() * 100, "med%": x.ret.median() * 100, "win%": (x.ret > 0).mean() * 100,
                      "p10%": x.ret.quantile(.1) * 100, "alpha%": x.alpha.mean() * 100, "alpha win%": (x.alpha > 0).mean() * 100})


for X in (.15, .25):
    q = r[r.X == X]
    print(f"\n=== buy at -{X:.0%}, hold {HOLD}d, {len(q)} episodes, {q.t.nunique()} stocks ===")
    print("\nby share of the drop explained by beta x SPY")
    print(q.groupby(pd.cut(q.share, [-1, .33, .66, 2], labels=["stock-specific (<1/3 market)", "mixed", "market (>2/3)"]),
                    observed=True).apply(summ).round(1).to_string())
    print("\nby SPY's own drawdown at the episode start")
    print(q.groupby(pd.cut(q.spy_dd, [-1, -.20, -.10, -.05, 0.01], labels=["SPY <=-20%", "SPY -10..-20%", "SPY -5..-10%", "SPY within 5%"]),
                    observed=True).apply(summ).round(1).to_string())
    print("\nby beta")
    print(q.groupby(pd.cut(q.beta, [-9, .8, 1.2, 9], labels=["beta <0.8", "0.8-1.2", ">1.2"]), observed=True).apply(summ).round(1).to_string())
    print("\nstock-specific drops, by era")
    s = q[q.share < .33]
    print(s.groupby(pd.cut(s.yr, [1989, 1999, 2009, 2019, 2030], labels=["1990-99", "2000-09", "2010-19", "2020+"]),
                    observed=True).apply(summ).round(1).to_string())
