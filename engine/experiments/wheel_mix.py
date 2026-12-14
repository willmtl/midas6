"""40% CAGR without margin: a cash-secured wheel on TQQQ (QQQ's call signal and earnings skip) at several put deltas,
and two-account splits QQQ final wheel / TQQQ wheel (never rebalanced, or rebalanced each January). No borrowing: each
put is secured by its own account's cash. $208,623 start, mid fills, 2020-03 to 2026-12.

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_mix.py
"""
import dataclasses

import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

CAP = 208623


def show(name, e):
    s = WH.stats(e); y = e.resample("YE").last(); y = y.pct_change().fillna(y.iloc[0] / e.iloc[0] - 1)
    c21 = (e.iloc[-1] / e[:"2020-12-31"].iloc[-1]) ** (252 / len(e["2021-01-01":])) - 1
    print(f"{name:34s}", " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()),
          f"cagr 2021+ {c21 * 100:.2f} | years", " ".join(f"{v * 100:.0f}" for v in y), flush=True)


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ", "TQQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    q = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~blk, fill=0.5)[0]
    show("QQQ final", q)
    best = None
    for pdl in (0.10, 0.15, 0.20, 0.25):
        for cd in (0.5, 0.3):
            e = WH.wheel(bt, "TQQQ", call, True, pd_=pdl, dte=7, exp_same=True, cd=cd, cap=CAP, puts=~blk, fill=0.5)[0]
            show(f"TQQQ put {pdl} call {cd}", e)
            if best is None or WH.stats(e)["sharpe"] > WH.stats(best[1])["sharpe"]:
                best = (f"put {pdl} call {cd}", e)
    t = best[1].reindex(q.index).ffill()
    rq, rt = q.pct_change().fillna(0), t.pct_change().fillna(0)
    for w in (0.2, 0.3, 0.4, 0.5):
        show(f"{1 - w:.0%} QQQ / {w:.0%} TQQQ {best[0]}", (1 - w) * q / q.iloc[0] * CAP + w * t / t.iloc[0] * CAP)
        g = []; v = [(1 - w) * CAP, w * CAP]
        for d in q.index:                                            # rebalance at the first session of each year
            if g and d.year != prev.year:
                tot = sum(v); v = [(1 - w) * tot, w * tot]
            v = [v[0] * (1 + rq[d]), v[1] * (1 + rt[d])]; g.append(sum(v)); prev = d
        show(f"  rebalanced yearly", pd.Series(g, q.index))


if __name__ == "__main__":
    main()
