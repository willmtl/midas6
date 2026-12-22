import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
def book(f):
    r = []
    for m in M:
        p = sorted(m["picks"], key=lambda x: -x["weight"])
        w = np.array(f(p), float)
        r.append(m["exposure"] * float(np.dot(w / w.sum(), [x["ret"] for x in p])) if w.sum() > 0 else 0.0)
    return pd.Series(r, [pd.Timestamp(m["date"]) for m in M])
chk = pd.Series([m["exposure"] * m["basket_ret"] for m in M], [pd.Timestamp(m["date"]) for m in M])
books = {"given weights": lambda p: [x["weight"] for x in p], "equal": lambda p: [1] * len(p),
         "top 3 by weight": lambda p: [x["weight"] if i < 3 else 0 for i, x in enumerate(p)],
         "top 5 by weight": lambda p: [x["weight"] if i < 5 else 0 for i, x in enumerate(p)],
         "drop top pick": lambda p: [x["weight"] if i else 0 for i, x in enumerate(p)],
         "cap 15%": lambda p: np.minimum([x["weight"] for x in p], 0.15 * sum(x["weight"] for x in p))}
print(f"check given vs official max abs diff {(book(books['given weights']) - chk).abs().max():.4f}; months {len(M)}; picks/month {np.mean([len(m['picks']) for m in M]):.1f}")
for nm, f in books.items():
    r = book(f)
    o = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        x = r[sl]; e = (1 + x).cumprod()
        o.append(f"{(e.iloc[-1] ** (12 / len(x)) - 1) * 100:6.1f} / {x.mean() / x.std() * 12 ** 0.5:.2f} / {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f}")
    print(f"  {nm:16s} {' | '.join(o)}", flush=True)
print("[all | to 2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
