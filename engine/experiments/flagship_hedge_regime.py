"""Flagship alone and IWM-hedged (h 0.5 / 1.0; always, or only in half- / full-exposure months).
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


ND = {m["date"]: m["ndate"] for m in M}


def show(nm, r):   # each month's return realised at ndate; windows by realisation date, equity from the prior close (base 1.0)
    r = r.dropna()
    rr = r.set_axis(pd.to_datetime(r.index.map(ND)))
    d0 = pd.to_datetime(pd.Series(r.index)).set_axis(rr.index)   # formation date = prior close of each month
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        x = rr[sl]
        st = stats(pd.concat([pd.Series([1.0], [d0[x.index[0]]]), (1 + x).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {x.mean() / x.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:18s} {' | '.join(out)}", flush=True)


show("no hedge", base)
c = prices("IWM", 2014).adj_close
ir = pd.Series({m["date"]: c.asof(pd.Timestamp(m["ndate"])) / c.asof(pd.Timestamp(m["date"])) - 1 for m in M}).loc["2016-12-01":]
print(f"half-exposure months {(off < 1).sum()} of {len(off)}; IWM mean in them {ir[off < 1].mean() * 100:+.2f}% vs {ir[off >= 1].mean() * 100:+.2f}%")
for h in (0.5, 1.0):
    for nm, g in (("always", off * 0 + 1), ("only half-exp months", (off < 1).astype(float)), ("only full-exp months", (off >= 1).astype(float))):
        show(f"IWM h {h} {nm}", base - h * g * off * (ir + 0.005 / 12))
