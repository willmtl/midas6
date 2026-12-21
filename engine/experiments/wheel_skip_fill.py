"""Use the mega-cap earnings skip window instead of sitting in cash (final QQQ wheel, $208,623, mid fills):
  pre: inside the window, sell the put on the expiry nearest the next report day (all six mega caps report after the
       close, so a put expiring that day settles before the report); only when that is 1-9 days away.
  cash-settled: in the window an in-the-money put at expiry is settled at intrinsic (as XND, cash-settled Nasdaq-100
       micro options) instead of assignment.
  wing: sell the 0.20 put in the window anyway, but buy the same-expiry put (1 - frac) x strike (put spread over the report).

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_skip_fill.py
"""
import dataclasses
import inspect

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

A = 'if sess_dte and right == "P" else dte, (dl'
SRC = inspect.getsource(WH.wheel)
assert SRC.count(A) == 1
X = '        if short and d >= short["exp_s"]:'
assert SRC.count(X) == 1
CASH = """        if CASHSET is not None and short and d >= short["exp_s"] and short["right"] == "P" and S[d] < short["strike"] and CASHSET.get(d, False):
            cash -= (short["strike"] - S[d]) * 100 * short["n"]; short = None; xp = True; log.append((d, "cash-settled"))
"""
SRC = SRC.replace(X, CASH + X)
WH.CASHSET = None
exec(SRC.replace(A, 'if sess_dte and right == "P" else (dte.get(f, 7) if isinstance(dte, pd.Series) else dte), (dl'), WH.__dict__)   # dte per sale day

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
s = pd.DatetimeIndex(bt.sessions)
blk = WH.earnings_block(s)
call = WH.rules(bt, "QQQ")["down+intra"]
ev = np.sort(pd.to_datetime(pd.concat([data.earnings(n).report_date for n in ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")])).unique())
nxt = pd.Series([(ev[ev >= d][0] - d).days if (ev >= d).any() else 99 for d in s], s)       # calendar days to the next report
pre_dte = nxt.where(nxt.between(1, 9), 7)
pre_ok = blk & nxt.shift(-1).between(1, 9)                        # decided on d, sold on the next session f
runs = [("earnings skip (final)", dict(puts=~blk)),
        ("pre: expiry on the next report day", dict(puts=~blk | pre_ok, dte=pre_dte)),
        ("pre, 0.15 delta", dict(puts=~blk | pre_ok, dte=pre_dte, pd_=pd.Series(np.where(blk, 0.15, 0.20), s))),
        ("pre, 0.10 delta", dict(puts=~blk | pre_ok, dte=pre_dte, pd_=pd.Series(np.where(blk, 0.10, 0.20), s)))] + \
    [(f"wing {w:g} in the window", dict(puts=None, wing=(w, blk))) for w in (0.03, 0.05, 0.08)]
runs += [("pre + cash-settled in the window", dict(puts=~blk | pre_ok, dte=pre_dte, cs=blk)),
         ("pre 0.10 + cash-settled in the window", dict(puts=~blk | pre_ok, dte=pre_dte, pd_=pd.Series(np.where(blk, 0.10, 0.20), s), cs=blk)),
         ("no skip, cash-settled in the window", dict(puts=None, cs=blk))]
for name, kw in runs:
    WH.CASHSET = kw.pop("cs", None)
    kw = dict(dict(pd_=0.20, dte=7), **kw)
    e, log = WH.wheel(bt, "QQQ", call, True, exp_same=True, cd=0.5, cap=208623, fill=0.5, **kw)
    st = WH.stats(e)
    print(f"{name:36s} assigned {sum(l[1] == 'assigned' for l in log):3d} cash-settled {sum(l[1] == 'cash-settled' for l in log):3d}", " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in st.items()), flush=True)
