"""Sector ETF momentum, top 2 (video WjaPSFGesQg, Indian sector ETFs + gold + silver, Nov 2022 - Oct 2026: 39% CAGR vs
Nifty 7.5%, ~3/4 of the profit from one gold and one silver trade). US version: 9 sector SPDRs + GLD + SLV, score =
0.5 x 3-month + 0.3 x 6-month + 0.2 x 12-month return, hold the top 2 (or 3) equally, rebalance at the first close of each
month; cash when SPY closed below its 200-day SMA at the previous month end. 5 bp per unit traded.
Per era: CAGR, Sharpe, max drawdown vs SPY; share of the gain from the best 10% of months.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/sector_mom2.py"""
import numpy as np
import pandas as pd
from engine import data

U = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "GLD", "SLV")
ERAS = (("06-13", "2006", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))
px = pd.DataFrame({t: data.bars(t, "2005-01-01").adj_close for t in U + ("SPY",)}).dropna()
me = px.groupby(px.index.to_period("M")).tail(1)           # month-end closes
first = px.groupby(px.index.to_period("M")).head(1).index  # trade at each month's first close
score = 0.5 * me[list(U)].pct_change(3) + 0.3 * me[list(U)].pct_change(6) + 0.2 * me[list(U)].pct_change(12)
on = me.SPY > px.SPY.rolling(200).mean().reindex(me.index)
r = px.pct_change().fillna(0)


def book(k, filt=True):
    w = pd.DataFrame(0.0, me.index, U)
    for d in me.index[12:]:
        if on[d] or not filt:
            w.loc[d, score.loc[d].nlargest(k).index] = 1 / k
    w.index = first[1:len(w) + 1] if len(first) > len(w) else list(first[1:]) + [px.index[-1] + pd.Timedelta(days=1)]
    w = w.reindex(px.index).ffill().fillna(0)
    held = w.shift().fillna(0)   # weights set at the first close earn from the next day
    return (held * r[list(U)]).sum(1) - w.diff().abs().sum(1).fillna(0) * 5e-4


def stats(x):
    eq = (1 + x).cumprod()
    m = x.groupby(x.index.to_period("M")).apply(lambda v: (1 + v).prod() - 1)
    top = m.nlargest(max(len(m) // 10, 1)).sum() / m.sum() if m.sum() > 0 else np.nan
    return (f"CAGR {eq.iloc[-1] ** (252 / len(x)) - 1:+6.1%} Sharpe {x.mean() / x.std() * np.sqrt(252):+.2f} "
            f"maxDD {(eq / eq.cummax() - 1).min():6.1%} top10% months {top:4.0%}")


out = [__doc__.splitlines()[0], ""]
books = {"top2 +SMA200": book(2), "top3 +SMA200": book(3), "top2 no filter": book(2, False), "SPY": r.SPY}
for name, a, z in (("all", "2006", "2026"),) + ERAS:
    out.append(name)
    for k, x in books.items():
        out.append(f"  {k:15s} {stats(x[a:z])}")
open("engine/reports/sector_mom2.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
