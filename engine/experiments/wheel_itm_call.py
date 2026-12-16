"""Final QQQ wheel, assigned shares replaced by a deep in-the-money call: at the assignment close the put is settled at
intrinsic and a ~LD-delta call with ~LDTE days left is bought instead of the 100-share lots (the freed cash earns
T-bills); it is sold and replaced once <= ROLL days are left, and sold at the close the short call is assigned
(called away). The usual 0.50-delta 7-day calls are sold against it on down+intra days. The long call trades at
ask - LF x spread / bid + LF x spread (LF 0: full spread, 0.5: mid), is marked at mid (intrinsic without a quote).
No quote at assignment: real shares as in the base. No dividends either way (QQQ ~0.6%/yr forgone by shares in the
engine too). chain_eod holds DTE <= 60 only, so "long-dated" = 30-60 days.
  deck-stack exec backend -- python -m engine.experiments.wheel_itm_call"""
import dataclasses
import inspect

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

LD, LDTE, ROLL, LF = 0.85, 55, 10, 0.5
SRC = inspect.getsource(WH.wheel)
REP = [
    ("    for i, d in enumerate(sess):\n", "    lc = None\n    for i, d in enumerate(sess):\n"),
    ('cash -= k * 100 * n; sh += 100 * n; log.append((d, "assigned"))',
     'lc = buy_lc(t, bt, d, n) if ITM else None; cash -= (k - S[d]) * 100 * n + (lc["cost"] if lc else S[d] * 100 * n); sh += 100 * n; log.append((d, "assigned"))'),
    ('cash += k * 100 * n; sh -= 100 * n; log.append((d, "called away"))',
     'cash += (k - S[d]) * 100 * n + (sell_lc(t, bt, d, lc) if lc else S[d] * 100 * n); lc = None; sh -= 100 * n; log.append((d, "called away"))'),
    ("            short = None\n        if (roll.get",
     "            short = None\n        if lc and (pd.Timestamp(lc['expiration']) - d).days <= ROLL:\n"
     "            cash += sell_lc(t, bt, d, lc); n_ = lc['n']; lc = buy_lc(t, bt, d, n_)\n"
     "            if lc is None:\n                cash -= S[d] * 100 * n_; log.append((d, 'lc to shares'))\n"
     "            else:\n                cash -= lc['cost']; log.append((d, 'lc rolled'))\n        if (roll.get"),
    ("        eq[d] = cash + sh * S[d]", "        eq[d] = cash + (mark_lc(t, bt, d, lc) if lc else sh * S[d])"),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
ITM = True


def buy_lc(t, bt, d, n):
    row = WH.pick(t.surface(d, "C", bt.rate[d]), LD, LDTE, (LD - 0.1, min(LD + 0.1, 0.99)), bt.cfg.costs)
    if row is None or not np.isfinite(row.ask):
        return None
    return dict(right="C", strike=row.strike, expiration=row.expiration, n=n, cost=(row.ask - LF * (row.ask - row.bid)) * 100 * n)


def _q(t, bt, d, lc):
    q = WH.quote(t, bt, d, lc)
    return q if q is not None and np.isfinite(q.bid) and np.isfinite(q.ask) and q.ask > 0 else None


def sell_lc(t, bt, d, lc):
    q = _q(t, bt, d, lc)
    return 100 * lc["n"] * (q.bid + LF * (q.ask - q.bid) if q is not None else max(t.close[d] - lc["strike"], 0))


def mark_lc(t, bt, d, lc):
    q = _q(t, bt, d, lc)
    return 100 * lc["n"] * ((q.bid + q.ask) / 2 if q is not None else max(t.close[d] - lc["strike"], 0))


WH.buy_lc, WH.sell_lc, WH.mark_lc = buy_lc, sell_lc, mark_lc
exec(SRC, WH.__dict__)


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    runs = [("base (shares)", dict(ITM=False))] + [
        (f"call d{ld} {ldte}d roll<={roll} fill {lf}", dict(ITM=True, LD=ld, LDTE=ldte, ROLL=roll, LF=lf))
        for ld, ldte, roll, lf in ((0.85, 55, 10, 0.5), (0.85, 55, 10, 0.0), (0.80, 55, 10, 0.5), (0.90, 55, 10, 0.5),
                                   (0.95, 55, 10, 0.5), (0.85, 40, 10, 0.5), (0.85, 30, 7, 0.5), (0.90, 55, 20, 0.5))]
    for name, kw in runs:
        WH.__dict__.update(kw); globals().update(kw)
        e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
        s = WH.stats(e)
        cnt = {k: sum(l[1] == k for l in log) for k in ("assigned", "lc rolled", "lc to shares", "called away")}
        print(f"{name:34s}", cnt, " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()), flush=True)


if __name__ == "__main__":
    main()
