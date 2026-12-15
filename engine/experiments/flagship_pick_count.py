"""Flagship by the month's pick count: mean / std of the basket by count bucket, and books that scale exposure by count
(x0.5 when picks <= 3; x1.5 when picks >= 6, borrow 5%/yr; the inverse; x1.5 or x2 when picks <= 3). State is known at formation. Monthly Sharpe."""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
ix = pd.to_datetime([m["date"] for m in M])
off = pd.Series([m["exposure"] * m["basket_ret"] for m in M], ix)
n = pd.Series([len([x for x in m["picks"] if x.get("ret") is not None]) for m in M], ix)


def line(r):
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        st = stats((1 + r[sl]).cumprod())
        out.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    return " | ".join(out)


for lo, hi in ((1, 3), (4, 5), (6, 7), (8, 99)):
    x = off[(n >= lo) & (n <= hi)]
    h1, h2 = x[:"2020-12-31"], x["2021-01-01":]
    print(f"  picks {lo}-{hi}: months {len(x):3d}  mean {x.mean() * 100:+5.2f}%  std {x.std() * 100:5.2f}%  Sharpe {x.mean() / x.std() * np.sqrt(12):.2f} | halves mean {h1.mean() * 100:+5.2f} / {h2.mean() * 100:+5.2f} (n {len(h1)}/{len(h2)})")
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
print(f"  {'official':28s} {line(off)}")
lev = lambda s: s * off - (s - 1).clip(lower=0) * 0.05 / 12
for name, s in (("x0.5 when picks <= 3", np.where(n <= 3, 0.5, 1)), ("x1.5 when picks >= 6", np.where(n >= 6, 1.5, 1)),
                ("both", np.where(n <= 3, 0.5, np.where(n >= 6, 1.5, 1))), ("inverse: x0.5 when >= 6", np.where(n >= 6, 0.5, 1)),
                ("x1.5 when picks <= 3", np.where(n <= 3, 1.5, 1)), ("x2 when picks <= 3", np.where(n <= 3, 2, 1)),
                ("x1.5 when <= 3, x0.75 4-7", np.where(n <= 3, 1.5, np.where(n <= 7, 0.75, 1)))):
    print(f"  {name:28s} {line(lev(pd.Series(s, ix)))}", flush=True)
