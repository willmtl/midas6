"""Exit grid for swing_scanner.py's BUY rules (since 1999, yfinance): target x stop x hold, realized bracket mean per trade, both halves (1999-2012 / 2013+).
9 = no target / no stop. Buy the next open."""
import itertools
import numpy as np, pandas as pd, yfinance as yf
from exits import bracket
from swing_scanner import ST, scan

px = yf.download(ST + ["SPY", "QQQ"], start="1998-01-01", auto_adjust=True, progress=False, group_by="ticker")
G = list(itertools.product((.05, .1, .15, .2, .3, 9), (-.1, -.15, -.2, -.3, -9), (10, 21, 42)))


def days(o, h, l, i, H, tp, sl):
    """sessions held under bracket()"""
    e, x = o[i + 1], np.flatnonzero((h[i + 1:i + H + 1] >= o[i + 1] * (1 + tp)) | (l[i + 1:i + H + 1] <= o[i + 1] * (1 + sl)))
    return x[0] + 1 if x.size else H


out = []
for t in ST:
    b = px[t].dropna()
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    for d, _, k, *_ in scan(t, b.Close, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= 1999 and i + 43 <= len(b):
            out += [(k, d.year >= 2013, tp, sl, H, 100 * bracket(o, h, l, c, i, H, tp, sl), days(o, h, l, i, H, tp, sl)) for tp, sl, H in G]
o = pd.DataFrame(out, columns=["rule", "late", "tp", "sl", "H", "r", "d"])
for k, g in o.groupby("rule"):
    s = g.groupby(["tp", "sl", "H"]).r.agg(["mean", lambda x: 100 * (x > 0).mean()]).set_axis(["mean", "win"], axis=1)
    s = s.join(g.groupby(["tp", "sl", "H", "late"]).r.mean().unstack().set_axis(["early", "late"], axis=1)).round(1)
    print(f"\n{k}  n={len(g) // len(G)}  (current: tp .1/.2, sl -.2, H 21 = {s.loc[(.2 if '30 +' in k or '25' in k else .1, -.2, 21)].tolist()})")
    print(s.sort_values("mean", ascending=False).head(8).to_string())
    C = [(.1, -.2, 21), (.2, -.2, 21), (.2, -9, 21), (9, -9, 21), (.2, -.3, 42), (.2, -9, 42), (.3, -9, 42), (9, -9, 42)]
    w = g.groupby(["tp", "sl", "H"]).agg(worst=("r", "min"), p5=("r", lambda x: x.quantile(.05)), days=("d", "mean"))
    w["per_day"] = s["mean"] / w.days
    print(s.join(w).loc[C].round(1).to_string())
