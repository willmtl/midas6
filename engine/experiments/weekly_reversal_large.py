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
w = c.resample("W-FRI").last()
r = w.pct_change()
print(f"stocks {c.shape[1]}, weeks {len(r)}", flush=True)


def show(nm, x):
    e = (1 + x.fillna(0)).cumprod()
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        y = x[sl].dropna()
        out.append(f"{stats(e[sl])['cagr'] * 100:6.1f} / {y.mean() / y.std() * np.sqrt(52):.2f} / {stats(e[sl])['max_dd'] * 100:6.1f}")
    print(f"  {nm:22s} {' | '.join(out)}", flush=True)


ew = r.mean(axis=1).shift(-1)
show("equal weight", ew)
for n in (3, 5, 10):
    for side, asc in (("losers", True), ("winners", False)):
        rk = r.rank(axis=1, ascending=asc)
        pick = (rk <= n) & r.notna()
        wt = pick.div(pick.sum(axis=1), axis=0)
        turn = wt.diff().abs().sum(axis=1)
        x = (wt * r.shift(-1)).sum(axis=1) - turn * 0.001
        show(f"{side} {n}", x)
        ex = (x - ew).dropna()
        print(f"    excess vs EW {ex.mean() * 52 * 100:+.1f}%/yr t {ex.mean() / ex.std() * np.sqrt(len(ex)):+.1f}", flush=True)
print("[2015+ | to 2020 | 2021+] cagr / weekly sharpe / max dd (weekly)")
