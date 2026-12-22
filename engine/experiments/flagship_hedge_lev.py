"""Flagship alone, IWM-hedged (h 0.5 / 1.0) and levered L x (5%/yr on the borrowed L-1, monthly) to the unhedged DD.
Otherwise as flagship_beta_hedge: flagship with a short index hedge: book = official month return - h x exposure x index month return (IWM or SPY,
close to close over date..ndate), h in 0..1, 0.5%/yr short cost on the hedge. Monthly frame, 2016-12+ (bars)."""
import json

import numpy as np
import pandas as pd

from engine import data
from engine.experiments.auditor_scan import prices
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})
off = pd.Series({m["date"]: m["exposure"] for m in M})
base, off = base.loc["2016-12-01":], off.loc["2016-12-01":]   # index bars start 2016-12-19
print(f"check official base (exposure-scaled basket) months {len(base)}", flush=True)


def show(nm, r):
    r = r.set_axis(pd.to_datetime(r.index))
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        rr = r[sl]   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
        st = stats(pd.concat([pd.Series(1.0, [rr.index[0] - pd.DateOffset(months=1)]), (1 + rr).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:18s} {' | '.join(out)}", flush=True)


show("no hedge", base)
c = prices("IWM", 2014).adj_close
ir = pd.Series({m["date"]: c.asof(pd.Timestamp(m["ndate"])) / c.asof(pd.Timestamp(m["date"])) - 1 for m in M}).loc["2016-12-01":]
for h in (0.5, 1.0):
    hb = base - h * off * (ir + 0.005 / 12)
    for L in (1.0, 1.2, 1.3, 1.4, 1.5):
        show(f"IWM h {h} x{L}", L * hb - (L - 1) * 0.05 / 12)
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
