"""Flagship sleeve hedged with an IWM collar: sell the ATM call at the bid and buy the put at m x spot (0.95 / 0.90) at the
ask, nearest expiration on or after the month end; at month end intrinsic if expiring, else close at ask (call) / bid (put).
Notional h x exposure. Vs short ATM call alone and short IWM (0.5%/yr), monthly frame 2020+."""
import json

import numpy as np
import pandas as pd

from engine import data
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None and m["date"] >= "2020-01-01"]
base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})
off = pd.Series({m["date"]: m["exposure"] for m in M})
px = data.bars("IWM", "2019-06-01").close
px.index = pd.DatetimeIndex(px.index).tz_localize(None).normalize()
ch = pd.concat([data.chain_eod("IWM", y) for y in range(2020, 2027)])
GC = dict(tuple(ch[ch.right == "C"].groupby("date")))
GP = dict(tuple(ch[ch.right == "P"].groupby("date")))
sess = pd.DatetimeIndex(sorted(GC))


def leg(d, n, m, right):
    """Short call (C) or long put (P) P&L per $1 of IWM notional over d..n, or nan."""
    G, sg = (GC, 1) if right == "C" else (GP, -1)
    op, cl = ("bid", "ask") if right == "C" else ("ask", "bid")
    d0 = sess[sess <= pd.Timestamp(d)][-1]
    n0 = sess[sess <= pd.Timestamp(n)][-1]
    s0, s1 = px.asof(d0), px.asof(n0)
    c = G[d0]
    c = c[(c.expiration >= n0) & (c[op] > 0)]
    if c.empty:
        return np.nan
    c = c[c.expiration == c.expiration.min()]
    k = c.iloc[(c.strike - m * s0).abs().argmin()]
    if k.expiration <= n0:
        v = max(sg * (s1 - k.strike), 0)
    else:
        e = G[n0]
        e = e[(e.expiration == k.expiration) & (e.strike == k.strike)]
        if e.empty:   # no closing quote: skip the month (fillna(0) = unhedged), not intrinsic (ignores time value)
            return np.nan
        v = e[cl].iloc[0]
    return (k[op] - v) / s0 if right == "C" else (v - k[op]) / s0


iwm = pd.Series({m["date"]: px.asof(pd.Timestamp(m["ndate"])) / px.asof(pd.Timestamp(m["date"])) - 1 for m in M})
C = pd.Series({m["date"]: leg(m["date"], m["ndate"], 1.0, "C") for m in M})
P = {mm: pd.Series({m["date"]: leg(m["date"], m["ndate"], mm, "P") for m in M}) for mm in (0.95, 0.90)}
print(f"short ATM call {C.mean() * 100:+.2f}%/month; " + ", ".join(f"put {mm} {p.mean() * 100:+.2f}%" for mm, p in P.items()), flush=True)


def show(nm, r):
    r = r.copy()
    r.index = pd.to_datetime(r.index)
    out = []
    for sl in (slice(None), slice(None, "2022-12-31"), slice("2023-01-01", None)):
        rr = r[sl]
        st = stats(pd.concat([pd.Series(1.0, [rr.index[0] - pd.DateOffset(months=1)]), (1 + rr).cumprod()]))   # base 1: keep each slice's first month
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:18s} {' | '.join(out)}", flush=True)


show("no hedge", base)
for h in (0.5, 1.0):
    show(f"short h {h}", base - h * off * (iwm + 0.005 / 12))
    show(f"call h {h}", base + h * off * C.fillna(0))
    for mm, p in P.items():
        show(f"collar {mm} h {h}", base + h * off * (C + p).fillna(0))
print("[2020+ | to 2022 | 2023+] cagr / monthly sharpe / max dd (monthly)")
