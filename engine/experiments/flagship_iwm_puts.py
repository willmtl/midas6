"""Flagship sleeve hedged with IWM puts instead of a short: at each formation date buy the put with the nearest expiration
on or after the month end, strike nearest m x spot (m 1.0 / 0.95), at the ask; at month end take intrinsic if it expires
that day, else the bid (the cached EOD chain). Notional h x exposure. Vs short IWM (0.5%/yr) on the same months, monthly
frame 2020+ (cached IWM chains start 2020)."""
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
ch = ch[ch.right == "P"]
G = dict(tuple(ch.groupby("date")))
sess = pd.DatetimeIndex(sorted(G))


def put_ret(d, n, m):
    """Put P&L per $1 of IWM notional over d..n, or nan."""
    d0 = sess[sess <= pd.Timestamp(d)][-1]
    n0 = sess[sess <= pd.Timestamp(n)][-1]
    s0, s1 = px.asof(d0), px.asof(n0)
    c = G[d0]
    c = c[(c.expiration >= n0) & (c.ask > 0)]
    if c.empty:
        return np.nan
    c = c[c.expiration == c.expiration.min()]
    k = c.iloc[(c.strike - m * s0).abs().argmin()]
    if k.expiration <= n0:
        v = max(k.strike - s1, 0)
    else:
        e = G[n0]
        e = e[(e.expiration == k.expiration) & (e.strike == k.strike)]
        v = e.bid.iloc[0] if len(e) else max(k.strike - s1, 0)
    return (v - k.ask) / s0


iwm = pd.Series({m["date"]: px.asof(pd.Timestamp(m["ndate"])) / px.asof(pd.Timestamp(m["date"])) - 1 for m in M})
P = {mm: pd.Series({m["date"]: put_ret(m["date"], m["ndate"], mm) for m in M}) for mm in (1.0, 0.95)}
for mm, p in P.items():
    print(f"put m {mm}: months {p.notna().sum()}/{len(p)}, mean P&L {p.mean() * 100:+.2f}%/month of notional (short IWM {-iwm.mean() * 100:+.2f}%)", flush=True)


def show(nm, r):
    e = (1 + r).cumprod()
    e.index = pd.to_datetime(e.index)
    out = []
    for sl in (slice(None), slice(None, "2022-12-31"), slice("2023-01-01", None)):
        x = e[sl]
        rr = r[e.index.isin(x.index)]
        st = stats(x)
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:18s} {' | '.join(out)}", flush=True)


show("no hedge", base)
for h in (0.5, 1.0):
    show(f"short h {h}", base - h * off * (iwm + 0.005 / 12))
    for mm, p in P.items():
        show(f"put {mm} h {h}", base + h * off * p.fillna(0))
print("[2020+ | to 2022 | 2023+] cagr / monthly sharpe / max dd (monthly)")
