"""Dip LEAPS (leaps_buy) plus covered calls once the name has recovered: from the session after its adj close is first within
`rec` of the 252-day high, sell the ~0.25-delta call nearest 35 DTE at the bid, hold it to expiry (pay intrinsic on the
raw close) or buy it back at the ask when the LEAPS exits, then sell the next one. rec=1: sell from the first day (a
plain poor man's covered call). Top-10 dd30, ATM calls, 10 slots at 2x share exposure, T-bills or QQQ for idle cash.
  deck-stack exec backend -- python -m engine.experiments.leaps_pmcc [target DTE=365]"""
import sys, types
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Ticker, pick
from engine.experiments.leaps_buy import portfolio_long, trades
from engine.experiments.leaps_dip import COSTS, START, chain_day, load_top, marks, stats
from engine.experiments import leaps_dip


def overlay(t, rec, delta=0.25, dte=35):
    """t with val = LEAPS bid + premiums kept - open short call at the ask (per pre-split share at entry), n_short."""
    tk, life = t["tk"], t["val"].index
    b = data.bars(tk)
    ok = (b.adj_close / b.adj_close.rolling(252, min_periods=120).max() - 1 >= -rec).shift(1, fill_value=False).reindex(life, fill_value=False)   # recovered at the prior close: sell at today's quotes
    split = {pd.Timestamp(d): r / f for d, f, r in zip(*data.splits(tk)[["execution_date", "split_from", "split_to"]].T.values)}
    m = lambda a, z: np.prod([r for s, r in split.items() if a < s <= z])
    short, kept, n, i = pd.Series(0.0, life), pd.Series(0.0, life), 0, 0
    while i < len(life) - 1:
        d = life[i]
        if not ok[d]:
            i += 1; continue
        ns = types.SimpleNamespace(chain={d: chain_day(tk, d, "call")}, close=b.close, tk=tk, divs={})
        row = pick(Ticker._surface(ns, d, "C", leaps_dip.rate.asof(d)), delta, dte, (delta - 0.1, delta + 0.1), COSTS)
        if row is None or row.strike * m(t["entry"], d) <= t["strike"]:   # short strike must sit above the LEAPS strike
            i += 1; continue
        k, exp, m1 = row.strike, row.expiration, m(t["entry"], d)
        end = min(exp, life[-1])
        ask = marks(tk, exp, k, d, end, split, "call", "ask").reindex(life[(life >= d) & (life <= end)]).ffill().fillna(row.ask) * m1
        if exp <= life[-1]:
            ask.iloc[-1] = max(b.close.asof(exp) * m(d, exp) - k, 0) * m1
        kept[life >= d] += row.bid * m1                               # premium received
        short[ask.index[:-1]] += ask.iloc[:-1]                        # open liability until expiry / LEAPS exit
        kept[life >= end] -= ask.iloc[-1]                             # bought back / settled
        n, i = n + 1, list(life).index(end) + (1 if end < life[-1] else 0)
        if end == life[-1]:
            break
    return t | dict(val=t["val"] + kept - short, n_short=n)


if __name__ == "__main__":
    dte = int(sys.argv[1]) if len(sys.argv) > 1 else 365
    from engine.experiments.income_etfs import total_return   # adj_close is split-only: benchmarks / parked cash with dividends
    qqq = total_return("QQQ")[0]
    qret = qqq.pct_change()
    _, names = load_top(10)
    sess = list(qqq.index[qqq.index >= START])
    based = lambda e: pd.concat([pd.Series(1e6, [qqq.index[qqq.index < e.index[0]][-1]]), e])   # base one session before the window: keeps day one
    base = [t for tk in names for t in trades(tk, 0.3, ("pct", 0.0), 60, 0.0, dte)]
    res = {}
    for rec in (None, 0.0, 0.05, 0.1, 1):
        tr = base if rec is None else [overlay(t, rec) for t in base]
        for park in (None, qret):
            e = portfolio_long([dict(t) for t in tr], 10, sess, 2, None, park)
            res[f"{'no calls' if rec is None else f'rec{rec:g}'}" + (" +QQQ" if park is not None else "")] = stats(based(e)) | dict(
                trades=len(tr), shorts=sum(t.get("n_short", 0) for t in tr),
                avg_ret=round(np.mean([t["val"].iloc[-1] / t["cost"] - 1 for t in tr]), 3))
    q0 = qqq[qqq.index < START].index[-1]
    res["QQQ"] = stats(qqq[qqq.index >= q0] / qqq[q0] * 1e6)
    print(pd.DataFrame(res).T.to_string())
