#!/usr/bin/env python3
"""TREND-FOLLOWING CLAIMS: does trend-following win through asymmetry, not accuracy?

Claims tested (from a chat answer, not from a source):
  1. win rate 35-45%
  2. losses small, a few big winners pay for everything (drop the best trade -> year turns negative)
  3. positive in 2008 and 2022, roughly flat 2011-2019
  4. named trades: 2008 short SPY / long TLT / short oil, 2014 short oil, 2022 short TLT / long USD /
     long oil, 2024 long cocoa, 1985-88 short USD/JPY

Systems:
  TURTLE  close-only Turtle System 2: enter on close beyond the prior 55-day high/low, exit on the
          opposite 20-day breakout or a 2N stop (N = 20-day mean |dClose|). No pyramiding, no costs.
          Each trade risks 0.5% of starting capital (1R); P&L summed, not compounded.
  TSMOM   sign of 12-month return, monthly rebalance, each asset scaled to 40%/yr vol / n assets
          (Moskowitz-Ooi-Pedersen 2012).

Universes: ETF (tradable, roll costs included, 2007+) and Yahoo continuous futures (2000+;
unadjusted front month, so roll gaps leak into returns: robustness check only).

Run in the backend container:
  deck-stack exec backend -- python -u engine/experiments/trend_claims.py
"""
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf

ETFS = ["SPY", "QQQ", "IWM", "EFA", "EEM", "EWJ", "TLT", "IEF", "LQD", "VNQ", "GLD", "SLV",
        "USO", "UNG", "DBA", "DBB", "DBC", "UUP", "FXE", "FXY", "FXB", "FXA", "FXC"]
FUTS = ["ES=F", "NQ=F", "ZN=F", "ZB=F", "GC=F", "SI=F", "HG=F", "CL=F", "HO=F", "ZC=F", "ZW=F",
        "ZS=F", "KC=F", "SB=F", "CT=F", "CC=F", "LE=F", "6E=F", "6J=F", "6B=F", "6A=F", "6C=F"]
RISK = 0.005  # capital risked per trade (1R)


def load(tickers, start):
    px = yf.download(tickers, start=start, progress=False, auto_adjust=True)["Close"]
    return px.dropna(how="all").ffill(limit=5)


def turtle(c, entry=55, exit_=20, stop_n=2.0):
    """Trades and daily P&L (in R) for one close series."""
    c = c.dropna()
    n = c.diff().abs().rolling(20).mean()
    hi_e, lo_e = c.rolling(entry).max().shift(), c.rolling(entry).min().shift()
    hi_x, lo_x = c.rolling(exit_).max().shift(), c.rolling(exit_).min().shift()
    pnl = pd.Series(0.0, index=c.index)
    trades, pos = [], 0
    for i, t in enumerate(c.index):
        p = c.iat[i]
        if pos:
            pnl.iat[i] = pos * (p - c.iat[i - 1]) / risk
            if (pos > 0 and (p < lo_x.iat[i] or p <= stop)) or (pos < 0 and (p > hi_x.iat[i] or p >= stop)):
                trades.append((t0, t, pos, pos * (p - e) / risk))
                pos = 0
            continue
        if np.isnan(n.iat[i]) or np.isnan(hi_e.iat[i]) or n.iat[i] == 0:
            continue
        if p > hi_e.iat[i] or p < lo_e.iat[i]:
            pos = 1 if p > hi_e.iat[i] else -1
            e, t0, risk = p, t, stop_n * n.iat[i]
            stop = e - pos * risk
    if pos:
        trades.append((t0, c.index[-1], pos, pos * (c.iat[-1] - e) / risk))
    return pd.DataFrame(trades, columns=["entry", "exit", "dir", "R"]), pnl


def run_turtle(px, label):
    trades, pnl = [], []
    for s in px:
        tr, p = turtle(px[s])
        trades.append(tr.assign(asset=s))
        pnl.append(p.rename(s))
    tr = pd.concat(trades, ignore_index=True)
    daily = pd.concat(pnl, axis=1).fillna(0).sum(axis=1) * RISK
    yearly = daily.groupby(daily.index.year).sum()

    w, l = tr[tr.R > 0], tr[tr.R <= 0]
    top = tr.R.sort_values(ascending=False)
    k = max(1, len(tr) // 10)
    print(f"\n=== TURTLE {label}: {len(tr)} trades, {px.index[0]:%Y-%m} to {px.index[-1]:%Y-%m} ===")
    print(f"[1] win rate {len(w) / len(tr):.1%}")
    print(f"[2] avg win {w.R.mean():+.2f}R  avg loss {l.R.mean():+.2f}R  payoff {w.R.mean() / -l.R.mean():.2f}  "
          f"median loss {l.R.median():+.2f}R  worst {tr.R.min():+.2f}R")
    print(f"    total {tr.R.sum():+.0f}R; top 10% trades {top.iloc[:k].sum():+.0f}R; "
          f"all other 90% {top.iloc[k:].sum():+.0f}R; best trade {top.iloc[0]:+.1f}R")
    tr["year"] = tr.exit.dt.year
    by = tr.groupby("year").R.agg(total="sum", best="max")
    by["ex_best"] = by.total - by.best
    flips = by[(by.total > 0) & (by.ex_best <= 0)]
    print(f"    years positive: {(by.total > 0).sum()}/{len(by)}; positive years that turn <=0 without their best trade: "
          f"{len(flips)}/{(by.total > 0).sum()} {list(flips.index)}")
    print("[3] yearly return (% of capital, non-compounded):")
    print("    " + "  ".join(f"{y}:{r:+.0%}" for y, r in yearly.items()))
    mid = yearly.loc[2011:2019]
    print(f"    2008 {yearly.get(2008, np.nan):+.1%}  2022 {yearly.get(2022, np.nan):+.1%}  "
          f"2011-19 mean {mid.mean():+.1%}/yr ({(mid > 0).sum()}/9 positive)")
    eq = daily.cumsum()
    print(f"    max drawdown {(eq - eq.cummax().clip(lower=0)).min():+.1%} of capital")
    return tr


def run_tsmom(px, label):
    r = px.pct_change(fill_method=None)
    vol = r.ewm(span=60).std() * np.sqrt(252)
    me = px.resample("ME").last()
    if px.index[-1] < pd.offsets.BMonthEnd().rollback(me.index[-1]):   # partial last month: not a full month
        me = me.iloc[:-1]
    sig = np.sign(me.pct_change(12, fill_method=None))
    w = (sig * 0.40 / vol.resample("ME").last()).clip(-5, 5)
    w = w.div(w.notna().sum(axis=1), axis=0)
    mret = me.pct_change(fill_method=None)
    port = (w.shift() * mret).sum(axis=1, min_count=1).dropna()
    port = port[port.index >= me.index[13]]
    per = (w.shift() * mret).stack()
    yearly = (1 + port).groupby(port.index.year).prod() - 1
    print(f"\n=== TSMOM {label}: {len(port)} months ===")
    print(f"[1] asset-month win rate {(per > 0).mean():.1%}; portfolio months positive {(port > 0).mean():.1%}")
    print(f"    CAGR {(1 + port).prod() ** (12 / len(port)) - 1:+.1%}  vol {port.std() * np.sqrt(12):.1%}  "
          f"Sharpe {port.mean() / port.std() * np.sqrt(12):.2f}")
    print("[3] yearly: " + "  ".join(f"{y}:{v:+.0%}" for y, v in yearly.items()))
    mid = yearly.loc[2011:2019]
    print(f"    2008 {yearly.get(2008, np.nan):+.1%}  2022 {yearly.get(2022, np.nan):+.1%}  "
          f"2011-19 mean {mid.mean():+.1%}/yr ({(mid > 0).sum()}/9 positive)")


def show(tr, asset, start, end, note):
    t = tr[(tr.asset == asset) & (tr.exit >= start) & (tr.entry <= end)]
    rows = "; ".join(f"{'L' if d > 0 else 'S'} {a:%Y-%m-%d}->{b:%Y-%m-%d} {r:+.1f}R"
                     for a, b, d, r in t[["entry", "exit", "dir", "R"]].itertuples(index=False))
    print(f"    {note:<26} {asset}: {rows or 'no trade'}")


if __name__ == "__main__":
    etf = load(ETFS, "2006-01-01")
    etf = etf[etf.index >= "2007-03-01"]
    fut = load(FUTS, "2000-01-01")
    spy = etf["SPY"].resample("YE").last().pct_change()
    print("SPY yearly: " + "  ".join(f"{d.year}:{v:+.0%}" for d, v in spy.dropna().items()))

    tr_e = run_turtle(etf, "ETF")
    run_tsmom(etf, "ETF")
    tr_f = run_turtle(fut, "FUTURES")
    run_tsmom(fut, "FUTURES")

    print("\n[4] named trades (Turtle, R = multiples of initial 2N risk)")
    for a, s, e, note in [("SPY", "2008-01", "2009-03", "2008 short stocks"),
                          ("TLT", "2008-06", "2009-01", "2008 long bonds"),
                          ("USO", "2008-07", "2009-03", "2008 short oil"),
                          ("USO", "2014-06", "2015-03", "2014 short oil"),
                          ("TLT", "2022-01", "2022-12", "2022 short bonds"),
                          ("UUP", "2022-01", "2022-12", "2022 long dollar"),
                          ("USO", "2022-01", "2022-12", "2022 long oil")]:
        show(tr_e, a, s, e, note)
    show(tr_f, "CC=F", "2023-06", "2024-12", "2023-24 long cocoa")
    cc = fut["CC=F"]
    print(f"    cocoa price 2023-01 {cc['2023-01'].iloc[0]:,.0f} -> peak {cc['2023':'2025'].max():,.0f} "
          f"on {cc['2023':'2025'].idxmax():%Y-%m-%d}")

    jpy = pd.read_csv("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXJPUS",
                      index_col=0, parse_dates=True, na_values=".").iloc[:, 0].dropna()
    tr_j, _ = turtle(jpy["1983":"1989"])
    show(tr_j.assign(asset="USDJPY"), "USDJPY", "1985-01", "1988-12", "1985-88 short USD/JPY")
    print(f"    USD/JPY 1985-02 peak {jpy['1985'].max():.0f} -> 1988 low {jpy['1988'].min():.0f}")
