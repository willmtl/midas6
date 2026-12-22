import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
ex = pd.Series([m["exposure"] for m in M], [pd.Timestamp(m["date"]) for m in M])
br = pd.Series([m["basket_ret"] for m in M], ex.index)
sp = pd.Series([m["spy_ret"] for m in M], ex.index)
print(f"exposure values {ex.round(2).value_counts().sort_index().to_dict()}")
print(f"basket ret when exposure<1: mean {br[ex < 1].mean() * 100:+.2f}% n {(ex < 1).sum()}; when 1: {br[ex >= 1].mean() * 100:+.2f}%")
print(f"spy when exposure<1: mean {sp[ex < 1].mean() * 100:+.2f}%, months up {(sp[ex < 1] > 0).mean():.2f}")
for nm, r in (("given, rest cash", ex * br), ("given, rest SPY", ex * br + (1 - ex) * sp), ("given, rest T-bill 4%", ex * br + (1 - ex) * 0.04 / 12)):
    o = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        x = r[sl]; e = (1 + x).cumprod()
        o.append(f"{(e.iloc[-1] ** (12 / len(x)) - 1) * 100:6.1f} / {x.mean() / x.std() * 12 ** 0.5:.2f} / {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f}")
    print(f"  {nm:16s} {' | '.join(o)}", flush=True)
print("[all | to 2020 | 2021+] cagr / monthly sharpe / max dd; cash earns 0")
