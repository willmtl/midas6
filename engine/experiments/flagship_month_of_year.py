"""Flagship by holding month (small-cap January / December tax-loss effects): mean official monthly return per calendar
month of the holding period, both halves, t-stat; flagged months only if both halves agree. Monthly frame."""
import json

import numpy as np
import pandas as pd

from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
b = pd.Series([m["exposure"] * m["basket_ret"] - m["spy_ret"] for m in M], pd.to_datetime([m["ndate"] for m in M]))
raw = pd.Series([m["exposure"] * m["basket_ret"] for m in M], b.index)
mo = (b.index - pd.Timedelta(days=5)).month   # month mostly held (formation at prior month end)
h = b.index.year <= 2020
print(f"all months: mean {raw.mean() * 100:+.2f}%, excess vs SPY {b.mean() * 100:+.2f}%")
for m in range(1, 13):
    x, a, c = b[mo == m], b[(mo == m) & h], b[(mo == m) & ~h]
    print(f"  month {m:2d}: n {len(x):2d}  raw {raw[mo == m].mean() * 100:+6.2f}%  excess {x.mean() * 100:+6.2f}%  t {x.mean() / x.std() * np.sqrt(len(x)):+.1f} | halves {a.mean() * 100:+6.2f} / {c.mean() * 100:+6.2f}")
