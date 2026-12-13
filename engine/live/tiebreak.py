"""Expiry tie-break study for the final wheel: when two expiries are equally far from 7 DTE the backtest's pick() takes
the chain file's row order, which is arbitrary. Random tie-breaks give the spread of outcomes; market-based rules
(tighter spread, more premium per day) are kept only if they beat it.

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/live/tiebreak.py
"""
import dataclasses

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH

pk = WH.pick


def tied(rule):
    """pick() that resolves equidistant expiries with rule(row_a, row_b) -> chosen row."""
    def p(surf, target, dte, *a, **k):
        if surf is None or surf.empty:
            return None
        e = surf.dte.unique(); d = np.abs(e - dte)
        if (d == d.min()).sum() < 2:
            return pk(surf, target, dte, *a, **k)
        rows = [r for r in (pk(surf[surf.dte == x], target, dte, *a, **k) for x in sorted(e[d == d.min()])) if r is not None]
        return rule(*rows) if len(rows) == 2 else (rows[0] if rows else None)
    return p


def spread(r):
    return (r.ask - r.bid) / ((r.ask + r.bid) / 2)


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions)); sig = WH.rules(bt, "QQQ")["down+intra"]
    rules = {"data order": pk, "earlier": tied(lambda a, b: a), "later": tied(lambda a, b: b),
             "tighter spread": tied(lambda a, b: a if spread(a) <= spread(b) else b),
             "more premium/day": tied(lambda a, b: a if a.bid / a.dte >= b.bid / b.dte else b)}
    rng = np.random.default_rng(0)
    for i in range(20):
        rules[f"random {i}"] = tied(lambda a, b: (a, b)[rng.integers(2)])

    res = {}
    for name, f in rules.items():
        WH.pick = f
        e, _ = WH.wheel(bt, "QQQ", sig, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, puts=~blk, fill=0.5)
        res[name] = WH.stats(e)
        print(name, " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in res[name].items()), flush=True)
    r = pd.DataFrame(res).T[["cagr", "sharpe", "max_dd"]]
    rand = r[r.index.str.startswith("random")]
    print("\nrandom ties (20 runs): median / 10th pct / 90th pct")
    print(rand.quantile([0.5, 0.1, 0.9]).round(4).to_string())
    for name in ("tighter spread", "more premium/day"):
        print(name, "beats", {k: f"{(rand[k] < r.loc[name, k]).mean():.0%}" for k in rand}, "of random runs")


if __name__ == "__main__":
    main()
