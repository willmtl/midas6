"""Option-leg P&L by the scenario at entry: SPY regime, stock trend (above EMA50), DD Independent score sign,
SPY 20-day realized vol tercile. Reads a backtest ledger; each close row is matched to the oldest open sale of
the same ticker, right and strike.
  deck-stack exec backend -- python -m engine.experiments.scenarios --tag ddscore --variant N"""
import argparse
import numpy as np
import pandas as pd
from engine import data, indicators as ind
from engine.config import Stock
from engine.run import OUT


def trades(led):
    opens, out = {}, []
    for r in led.itertuples():
        if r.kind in ("sell_P", "sell_C"):
            opens.setdefault((r.tk, r.kind[-1], r.strike), []).append(r)
        elif r.kind.split("_")[0] in ("buyback", "expire", "assign") and r.kind[-1] in "PC":
            q = opens.get((r.tk, r.kind[-1], r.strike))
            if q:
                o = q.pop(0)
                out.append(dict(tk=r.tk, right=r.kind[-1], open=pd.Timestamp(o.day), close=r.kind.split("_")[0],
                                pnl=r.realized if not np.isnan(r.realized) else o.amount))
    return pd.DataFrame(out)


def features(tk, days, spy):
    b = data.bars(tk)
    a = b["adj_close"]
    x = ind.independent(a, spy, Stock()).assign(up=a > ind.ema(a, 50))
    return x.reindex(days, method="ffill")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="ddscore")
    ap.add_argument("--variant", default="N")
    a = ap.parse_args()
    t = trades(pd.read_csv(OUT / a.tag / f"ledger_{a.variant}.csv"))
    spy = data.bars("SPY")["adj_close"]
    reg = ind.market_regime(spy)
    rv = spy.pct_change().rolling(20).std() * np.sqrt(252)
    t["regime"] = reg.reindex(t.open, method="ffill").values
    t["spy_rv"] = pd.qcut(rv.reindex(t.open, method="ffill").values, 3, labels=["low", "mid", "high"])
    f = pd.concat([features(tk, g.open, spy).set_axis(g.index) for tk, g in t.groupby("tk")]).reindex(t.index)   # groupby sorts by tk; np.where below assigns by position
    t["trend"] = np.where(f.up, "above50", "below50")
    t["dd_ind"] = np.where(f.isortino > 0, "dd+", "dd-")
    for right, g in t.groupby("right"):
        print(f"\n== {right}: {len(g)} trades, P&L {g.pnl.sum():,.0f}, win {(g.pnl > 0).mean():.0%}")
        for col in ("regime", "trend", "dd_ind", "spy_rv", "close"):
            s = g.groupby(col, observed=True).pnl.agg(["count", "sum", "mean", lambda p: (p > 0).mean()])
            s.columns = ["n", "pnl", "avg", "win"]
            print(s.round({"pnl": 0, "avg": 0, "win": 2}).to_string(), "\n")
        s = g.groupby(["trend", "dd_ind"]).pnl.agg(["count", "sum"]).round(0)
        print(s.to_string())
