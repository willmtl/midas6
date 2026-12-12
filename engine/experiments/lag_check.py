"""Look-ahead check: rerun variants with every daily indicator lagged one more session. A real edge degrades
gently; a leak (a signal that sees its own fill day) collapses.
  deck-stack exec backend -- python -m engine.experiments.lag_check --variants L,N"""
import argparse
from engine.backtest import Backtest, VARIANTS
from engine.config import Config
from engine.run import report

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", default="L,N")
    ap.add_argument("--start", default="2020-03-02")
    a = ap.parse_args()
    bt = Backtest(Config(), a.start)
    for t in bt.t.values():
        t.ind = t.ind.shift(1)
    report(bt, {k: VARIANTS[k] for k in a.variants.split(",")}, "lag1", "Indicators lagged one session",
           "Every Ticker.ind column shifted one session (signals one day staler than the backtest's).")
