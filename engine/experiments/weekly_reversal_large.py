"""Weekly short-term reversal (Lehmann 1990) on the 65 large caps with cached option chains (survivor-biased list, ETFs
dropped): each Friday close buy the n worst (or best) prior-week returns, equal weight, hold one week; vs equal weight of
all. Cost 10 bp per side on turnover. 2015+."""
import os

import numpy as np
import pandas as pd

from engine import data
from engine.experiments.auditor_scan import prices
from engine.metrics import stats

ETF = {"SPY", "QQQ", "IWM", "DIA", "GLD", "TLT", "XLE", "XLF", "XLK", "SMH", "EEM", "EFA", "HYG", "SLV", "USO", "XBI", "KRE", "ARKK", "GDX"}
tks = [t for t in sorted(os.listdir(data.ROOT / "chain_eod")) if t not in ETF]
C = {}
for t in tks:
    try:
        C[t] = prices(t, 2014).adj_close
    except Exception:
        pass
c = pd.DataFrame(C).loc["2015-01-01":]
if c.index[-1].dayofweek < 4:   # partial last week (data ends mid-week): drop it before the weekly resample
    c = c[c.index < c.index[-1].normalize() - pd.Timedelta(days=c.index[-1].dayofweek)]
w = c.resample("W-FRI").last()
r = w.pct_change()
print(f"stocks {c.shape[1]}, weeks {len(r)}", flush=True)


def show(nm, x):
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        y = x[sl].dropna()   # base 1.0 a week before the first return: stats() measures from the first level, keep week one
        st = stats(pd.concat([pd.Series(1.0, [y.index[0] - pd.Timedelta(weeks=1)]), (1 + y).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {y.mean() / y.std() * np.sqrt(52):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:22s} {' | '.join(out)}", flush=True)


ew = r.mean(axis=1).shift(-1)
show("equal weight", ew)
for n in (3, 5, 10):
    for side, asc in (("losers", True), ("winners", False)):
        rk = r.rank(axis=1, ascending=asc)
        pick = (rk <= n) & r.notna()
        wt = pick.div(pick.sum(axis=1), axis=0).fillna(0)   # 0 not NaN so the first week pays its entry turnover
        turn = wt.diff().abs().sum(axis=1)
        x = (wt * r.shift(-1)).sum(axis=1) - turn * 0.001
        x = x.where(pick.any(axis=1) & r.shift(-1).notna().any(axis=1))   # no book / no next week (last row): NaN, not a 0 or cost-only week
        show(f"{side} {n}", x)
        ex = (x - ew).dropna()
        print(f"    excess vs EW {ex.mean() * 52 * 100:+.1f}%/yr t {ex.mean() / ex.std() * np.sqrt(len(ex)):+.1f}", flush=True)
print("[2015+ | to 2020 | 2021+] cagr / weekly sharpe / max dd (weekly)")
