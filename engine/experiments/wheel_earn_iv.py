"""Instead of the mega-cap earnings skip, sell the put inside the earnings window only at the IV peak: the session k
sessions before a report (k = 0: the report day's close, most mega caps report after the close). Final QQQ wheel,
$208,623 start, mid fills, 2020-03 to 2026-12. Also prints QQQ's 7-day ATM put IV on those days vs the rest.

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_earn_iv.py
"""
import dataclasses

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

NAMES = ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
s = pd.DatetimeIndex(bt.sessions)
blk = WH.earnings_block(s)
call = WH.rules(bt, "QQQ")["down+intra"]


def pre(k, names=NAMES):
    """True on the session k sessions before a report of one of names."""
    i = s.searchsorted(pd.to_datetime(pd.concat([data.earnings(n).report_date for n in names])).values) - k
    return pd.Series(np.isin(np.arange(len(s)), i[(i >= 0) & (i < len(s))]), s)


iv = pd.Series({d: (lambda w: w.iv.iloc[(w.strike - bt.t["QQQ"].ind.adj.get(d, np.nan)).abs().argmin()] if w is not None and len(w) else np.nan)(
    (lambda w: w[w.dte == w.dte.unique()[np.abs(w.dte.unique() - 7).argmin()]] if w is not None and len(w) else None)(bt.t["QQQ"].surface(d, "P", bt.rate[d])))
    for d in s[::1]})
for k in (0, 1, 2, 5):
    print(f"7d ATM put IV, {k} sessions before a report: {iv[pre(k)].median():.3f} vs other days {iv[~pre(k)].median():.3f}", flush=True)
runs = [("earnings skip (final)", ~blk, 0.20), ("no skip", None, 0.20)] + \
    [(f"skip, but sell {k} sessions before a report", ~blk | pre(k), 0.20) for k in (0, 1, 2)] + \
    [("skip, but sell report day 0.10 delta", ~blk | pre(0), pd.Series(np.where(blk & pre(0), 0.10, 0.20), s)),
     ("skip, but sell report day, NVDA only", ~blk | pre(0, ("NVDA",)), 0.20)]
for name, p, dl in runs:
    e, log = WH.wheel(bt, "QQQ", call, True, pd_=dl, dte=7, exp_same=True, cd=0.5, cap=208623, puts=p, fill=0.5)
    st = WH.stats(e)
    print(f"{name:42s}", " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in st.items()), flush=True)
