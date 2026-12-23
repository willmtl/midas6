"""Flagship sleeve hedged with IWM put spreads: buy the put at m1 x spot (ask), sell the put at m2 x spot (bid), nearest expiry on or
after the month end, closed at month end (bid / ask, or intrinsic). Notional h x exposure, vs short IWM and the plain long put.
Monthly frame 2020+, leg() as flagship_iwm_collar plus a short-put side (SP)."""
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
    G, sg = (GC, 1) if right == "C" else (GP, -1)  # SP: short put
    op, cl = ("bid", "ask") if right in ("C", "SP") else ("ask", "bid")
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
    return (k[op] - v) / s0 if right in ("C", "SP") else (v - k[op]) / s0


iwm = pd.Series({m["date"]: px.asof(pd.Timestamp(m["ndate"])) / px.asof(pd.Timestamp(m["date"])) - 1 for m in M})
C = pd.Series({m["date"]: leg(m["date"], m["ndate"], 1.0, "C") for m in M})
P = {mm: pd.Series({m["date"]: leg(m["date"], m["ndate"], mm, "P") for m in M}) for mm in (1.0, 0.95, 0.90)}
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
SP = {mm: pd.Series({m["date"]: leg(m["date"], m["ndate"], mm, "SP") for m in M}) for mm in (0.90, 0.85, 0.80)}
spreads = {"1.00/0.90": P[1.0] + SP[0.90], "0.95/0.85": P[0.95] + SP[0.85], "1.00/0.80": P[1.0] + SP[0.80]}
print(", ".join(f"spread {k} {v.mean() * 100:+.2f}%/month" for k, v in spreads.items()), flush=True)
for h in (0.5, 1.0, 1.5):
    show(f"short h {h}", base - h * off * (iwm + 0.005 / 12))
    show(f"put 1.0 h {h}", base + h * off * P[1.0].fillna(0))
    for k, v in spreads.items():
        show(f"spread {k} h {h}", base + h * off * v.fillna(0))
print("[2020+ | to 2022 | 2023+] cagr / monthly sharpe / max dd (monthly)")
