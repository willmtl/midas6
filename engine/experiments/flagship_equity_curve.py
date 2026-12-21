"""Flagship equity-curve gate: next month's exposure set by the official book's own past (exposure x basket_ret, known
at formation). Off = scale x 0.5 or 0 (cash 0) when the trailing k-month book return (k = 1, 3, 6) is below 0, or when
the book equity is below its 6/10-month average; plus the reverse (cut after gains). Monthly Sharpe."""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
z = pd.Series([m["exposure"] * m["basket_ret"] for m in M], pd.to_datetime([m["date"] for m in M]))
eq = (1 + z).cumprod()
G = {f"past {k}m < 0": (1 + z).rolling(k).apply(np.prod, raw=True) < 1 for k in (1, 3, 6)}
G.update({f"equity < {k}m avg": eq < eq.rolling(k).mean() for k in (6, 10)})


ND = pd.to_datetime([m["ndate"] for m in M])   # each month's return is realised at ndate


def line(r):   # windows by realisation date, equity from the prior close (formation date, base 1.0)
    out = []
    rr = r.set_axis(ND)
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        x = rr[sl]
        st = stats(pd.concat([pd.Series([1.0], [r.index[rr.index.get_loc(x.index[0])]]), (1 + x).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {x.mean() / x.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    return " | ".join(out)


print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
print(f"  {'official':28s}          {line(z)}")
for name, g in G.items():
    off = g.shift(1, fill_value=False).astype(bool)   # state at formation = known past
    for sc in (0.5, 0):
        for rev in (0, 1):
            m = ~off if rev else off
            print(f"  {('NOT ' if rev else '') + name + f' x{sc}':28s} {m.mean() * 100:3.0f}% off  {line(z.where(~m, z * sc))}", flush=True)
