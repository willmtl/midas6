"""Three new ideas on the final wheel (QQQ, 7-day, 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same,
mega-cap earnings skip, live tighter-spread tie rule, mid fills), 2020-03 to 2026-12:
  rescue: a put in the money at its expiry close is bought back at intrinsic + 0.02 and the next week's put at the same
      strike is sold on that close (roll out for a credit) instead of taking assignment; only while the close is within
      RESCUE of the strike (deeper: assignment as usual).
  vol rank: put delta hi when QQQ's 20-day realized vol is above its 1-year median, lo otherwise.
  dip: put delta hi while QQQ is at least x below its 252-day high (get assigned on deep dips), 0.20 otherwise.

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_ideas3.py
"""
import dataclasses
import inspect

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

RESCUE = None
EXPIRY = '''        if RESCUE and short and d >= short["exp_s"] and short["right"] == "P" and short["strike"] * (1 - RESCUE) < S[d] < short["strike"] and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            cash -= (short["strike"] - S[d] + 0.02) * 100 * short["n"]; rk = short["strike"]; short = None; xp = True; log.append((d, "rescued"))
        if short and d >= short["exp_s"]:                          # expiry: settle on this close
'''
SRC = inspect.getsource(WH.wheel)
SRC = SRC.replace('''        if short and d >= short["exp_s"]:                          # expiry: settle on this close\n''', EXPIRY) \
    .replace("xp = rt = False; rx = None", "xp = rt = False; rx = rk = None") \
    .replace("                if row is not None:\n                    n = ch[1]", "                row = same_k(t.surface(f, right, bt.rate[f]), rk, dte) if rk is not None and right == \"P\" else row\n                if row is not None:\n                    n = ch[1]")
assert SRC.count("rescued") == 1 and SRC.count("same_k(") == 1 and SRC.count("rk = None") == 1
exec(SRC, WH.__dict__)


def same_k(s, k, dte):
    """The put at the expiry nearest dte, strike nearest k."""
    if s is None or s.empty:
        return None
    s = s[s.dte == s.dte.unique()[np.abs(s.dte.unique() - dte).argmin()]]
    return s.iloc[np.abs(s.strike - k).argmin()]


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick, WH.same_k = tied(lambda a, b: a if spread(a) <= spread(b) else b), same_k
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    x = bt.t["QQQ"].ind.adj
    rv = x.pct_change().rolling(20).std(); hv = rv > rv.rolling(252).median()
    dd = x / x.rolling(252, min_periods=1).max() - 1
    runs = [("base", None, 0.20)] + [(f"rescue {r:g}", r, 0.20) for r in (0.02, 0.05, 0.10, 1.0)] + \
        [(f"vol rank hi {h:g} lo {lo:g}", None, pd.Series(np.where(hv, h, lo), x.index)) for h, lo in ((0.25, 0.15), (0.30, 0.20), (0.15, 0.25), (0.20, 0.15), (0.25, 0.20))] + \
        [(f"dip {g:g} delta {h:g}", None, pd.Series(np.where(dd <= -g, h, 0.20), x.index)) for g in (0.10, 0.15, 0.20) for h in (0.30, 0.40, 0.50)]
    global RESCUE
    for name, RESCUE, pdl in runs:
        WH.RESCUE = RESCUE
        e, log = WH.wheel(bt, "QQQ", call, True, pd_=pdl, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
        s = WH.stats(e)
        print(f"{name:28s}", {k: sum(l[1] == k for l in log) for k in ("assigned", "rescued")},
              " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()), flush=True)


if __name__ == "__main__":
    main()
