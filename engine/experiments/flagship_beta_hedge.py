"""Flagship with a short index hedge: book = official month return - h x exposure x index month return (IWM or SPY,
close to close over date..ndate, total return: a short pays the dividends), h in 0..1, 0.5%/yr short cost on the hedge. Monthly frame, 2016-12+ (bars)."""
import json

import numpy as np
import pandas as pd

from engine import data
from engine.experiments.income_etfs import total_return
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
for ix in ("IWM", "SPY"):
    c = total_return(ix, "2014-01-01")[0]   # total return: the short hedge pays the index dividends
    ir = pd.Series({m["date"]: c.asof(pd.Timestamp(m["ndate"])) / c.asof(pd.Timestamp(m["date"])) - 1 for m in M}).loc["2016-12-01":]
    print(f"{ix} first bar {c.index[0].date()}, nan months {list(ir[ir.isna()].index)}", flush=True)
    b = np.cov(base, ir)[0, 1] / ir.var()
    print(f"{ix}: flagship beta {b:.2f}, corr {base.corr(ir):.2f}", flush=True)
    for h in (0.25, 0.5, 0.75, 1.0):
        show(f"{ix} h {h}", base - h * off * (ir + 0.005 / 12))
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
