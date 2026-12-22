import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
P = [p for m in M for p in m["picks"]]
mae = pd.Series([p.get("mae") for p in P], dtype=float)
print(f"picks {len(P)}, mae present {mae.notna().mean():.2f}, mae quantiles 10/50/90% {mae.quantile([.1, .5, .9]).round(3).tolist()}")
def book(X, slip):
    r = []
    for m in M:
        pk = [p for p in m["picks"] if p.get("ret") is not None]   # unpriced picks would crash the dot product
        w = np.array([p["weight"] for p in pk], float)
        rr = [p["ret"] + ((1 + p["ret"]) / (1 - X) - 1 - slip) * (p["mae"] <= -X) - 0.05 / 12 * (p["mae"] <= -X) if X and p.get("mae") is not None else p["ret"] for p in pk]
        r.append(m["exposure"] * float(np.dot(w / w.sum(), rr)))
    return pd.Series(r, [pd.Timestamp(m["date"]) for m in M])
for X in (None, 0.08, 0.10, 0.15, 0.20, 0.25):
    for slip in ((0.0,) if X is None else (0.0, 0.02)):
        r = book(X, slip)
        o = []
        for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
            x = r[sl]; e = (1 + x).cumprod()
            o.append(f"{(e.iloc[-1] ** (12 / len(x)) - 1) * 100:6.1f} / {x.mean() / x.std() * 12 ** 0.5:.2f} / {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f}")
        hit = 0 if X is None else (mae <= -X).mean()
        print(f"  add at -{X} slip {slip:.2f}  {' | '.join(o)}  hit {hit:.2f}", flush=True)
print("[all | to 2020 | 2021+] cagr / monthly sharpe / max dd; add 1x more at -X (margin 5%/yr), minus slip; buy at exactly -X")
