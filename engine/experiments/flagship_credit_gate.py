"""Flagship credit gate: half exposure at formation when credit stress is rising. Signals (known at the formation close):
Moody's BAA-10y spread (FRED BAA10Y, curl'd to engine/live/state/BAA10Y.csv) above its 63-session mean or up 3 months;
HYG/IEF price ratio below its 63-session mean. Monthly frame, official book (exposure x basket_ret)."""
import json

import numpy as np
import pandas as pd

from engine import data
from engine.experiments.auditor_scan import prices
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
dates = pd.to_datetime([m["date"] for m in M])
b = pd.Series([m["exposure"] * m["basket_ret"] for m in M], dates)
baa = pd.read_csv("engine/live/state/BAA10Y.csv", index_col=0, parse_dates=True).iloc[:, 0].pipe(pd.to_numeric, errors="coerce").ffill().shift()   # FRED posts day d the next day: known at the formation close = prior day
ratio = prices("HYG", 2014).adj_close / prices("IEF", 2014).adj_close
at = lambda s: s.reindex(s.index.union(dates)).ffill().reindex(dates)
sig = {
    "BAA > 63d mean": at(baa > baa.rolling(63).mean()),
    "BAA up 3m": at(baa.diff(63) > 0),
    "BAA up 3m > 0.25": at(baa.diff(63) > 0.25),
    "HYG/IEF < 63d mean": at(ratio < ratio.rolling(63).mean()),
    "HYG/IEF < 126d mean": at(ratio < ratio.rolling(126).mean()),
}


def show(nm, r):
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        rr = r[sl]   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
        st = stats(pd.concat([pd.Series(1.0, [rr.index[0] - pd.DateOffset(months=1)]), (1 + rr).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:22s} {' | '.join(out)}", flush=True)


show("official", b)
for nm, s in sig.items():
    s = s.fillna(False).astype(bool)
    print(f"  {nm}: on {s.mean():.2f}, mean on {b[s].mean() * 100:+.2f}% off {b[~s].mean() * 100:+.2f}%", flush=True)
    show(f"half when {nm}", b.where(~s, b * 0.5))
    show(f"half unless {nm}", b.where(s, b * 0.5))
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
