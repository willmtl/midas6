"""Residual momentum on $50B+ stocks: hold the top N by stock-specific (market and sector stripped) past return.
Universe = mega_news.universe(year) (point in time, $50B+ on the year's first session). Each month-end: window = the
252 sessions before it minus the last 21 (12-1 momentum). Per stock: best sector ETF = highest correlation in the
window (as in mega_30_drivers); OLS of daily log return on SPY and that ETF's SPY residual; score = sum of the
residuals / their std (Blitz-Huij-Martens residual momentum). Hold the top N equal weight for the month (buy and
hold within the month), 10 bps per side on turnover. Compared with raw 12-1 momentum top N, the equal-weight
universe, SPY and QQQ. Names with no bars later in the month count 0% for the rest of it.
  deck-stack exec backend -- python -m engine.experiments.mega_resid_mom [--top 10]"""
import os
import argparse, datetime as dt
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.run import OUT
from engine.experiments.auditor_scan import prices
from engine.experiments.mega_news import universe

ETFS = ["XLK", "XLY", "XLP", "XLE", "XLF", "XLV", "XLI", "XLB", "XLU", "SMH"]   # XLC/XLRE start too late
COST = 0.001


def scores(R, lr, members):
    """resid / raw momentum score per member over the window rows R (log returns)."""
    spy, out = lr.SPY, {}
    X = lr[ETFS]
    eres = X - np.outer(spy, X.apply(lambda e: np.polyfit(spy, e, 1)[0]))
    for tk in members:
        y = R[tk]
        if y.notna().sum() < 200:
            continue
        m = y.notna()
        best = X[m].corrwith(y[m]).idxmax()
        A = np.column_stack([np.ones(m.sum()), spy[m], eres[best][m]])
        e = y[m] - A @ np.linalg.lstsq(A, y[m], rcond=None)[0]
        out[tk] = dict(resid=e.sum() / e.std(), raw=y[m].sum())
    return pd.DataFrame(out).T


def main(start, top):
    uni = pd.concat([universe(y) for y in range(start, dt.date.today().year + 1)])
    lr = pd.DataFrame({t: data.bars(t, f"{start - 1}-01-01").adj_close for t in ["SPY", "QQQ"] + ETFS}).pipe(np.log).diff()
    px = {}
    for tk in uni.ticker.unique():
        try:
            b = prices(tk, start - 1)
        except Exception as ex:
            print(tk, "skipped:", type(ex).__name__, ex)
            continue
        if len(b):
            px[tk] = b.adj_close
    P = pd.DataFrame(px).reindex(lr.index)
    R, D = np.log(P).diff(), P.pct_change()
    lr = lr.dropna()
    idx = lr.index
    ends = [i for i in range(252, len(idx) - 1) if idx[i].month != idx[i + 1].month]
    books = {k: [] for k in ["resid", "raw", "all"]}
    prev = {k: set() for k in books}
    for a, b in zip(ends, ends[1:] + [len(idx) - 1]):
        members = set(uni[uni.year == idx[a].year].ticker) & set(R.columns)
        w = slice(idx[a - 252], idx[a - 21])
        s = scores(R.loc[w], lr.loc[w], members)
        picks = {"resid": set(s.resid.nlargest(top).index), "raw": set(s.raw.nlargest(top).index), "all": set(s.index)}
        fwd = D.loc[idx[a + 1]:idx[b]]
        for k, p in picks.items():
            grow = (1 + fwd[list(p)].fillna(0)).cumprod().mean(axis=1)       # equal weight, buy and hold in the month
            turn = len(p ^ prev[k]) / max(len(p), 1)
            daily = grow.pct_change().fillna(grow.iloc[0] - 1)
            daily.iloc[0] -= COST * turn
            books[k].append(daily)
            prev[k] = p
    eq = pd.DataFrame({k: (1 + pd.concat(v)).cumprod() for k, v in books.items()})
    eq = pd.concat([pd.DataFrame(1.0, [idx[ends[0]]], eq.columns), eq])   # $1 base at the first formation close
    for t in ["SPY", "QQQ"]:
        eq[t] = np.exp(lr[t].loc[eq.index].iloc[1:].cumsum()).reindex(eq.index, fill_value=1.0)
    rows = {k: stats(eq[k], eq.SPY) for k in eq}
    print(f"top {top}, monthly, {eq.index[0].date()} to {eq.index[-1].date()}, 10 bps per side")
    print(pd.DataFrame(rows).T[["cagr", "vol", "max_dd", "sharpe", "beta", "alpha"]].to_string(float_format=lambda v: f"{v:+.2f}"))
    ex = eq.pct_change()[eq.index.year != 2020].dropna()   # returns before the cut: else the 2019->2021 jump holds all of 2020
    print("\nex-2020 CAGR:", {k: f"{(1 + ex[k]).prod() ** (252 / len(ex)) - 1:+.1%}" for k in eq})
    print("\nby year")
    print(eq.resample("YE").last().pct_change().fillna(eq.resample("YE").last().iloc[0] - 1)
          .set_index(eq.resample("YE").last().index.year).to_string(float_format=lambda v: f"{v:+.1%}"))
    (OUT / "mega_news").mkdir(parents=True, exist_ok=True)
    _dst = OUT / "mega_news" / f"resid_mom_top{top}.csv"
    _tmp = str(_dst) + ".tmp"
    eq.to_csv(_tmp)
    os.replace(_tmp, _dst)
    return eq


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=2017)
    ap.add_argument("--top", type=int, default=10)
    main(ap.parse_args().start, ap.parse_args().top)
