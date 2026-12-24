"""Flagship sleeve hedged with short QQQ calls instead of a short: at each formation date sell the call with the nearest
expiration on or after the month end, strike nearest m x spot (m 1.0 / 1.05), at the bid; at month end pay intrinsic if it
expires that day, else buy back at the ask. Notional h x exposure. Vs short QQQ (0.5%/yr), monthly frame 2020+."""
import json

import numpy as np
import pandas as pd

from engine import data
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None and m["date"] >= "2020-01-01"]
base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})
off = pd.Series({m["date"]: m["exposure"] for m in M})
px = data.bars("QQQ", "2019-06-01").close
px.index = pd.DatetimeIndex(px.index).tz_localize(None).normalize()
ch = pd.concat([data.chain_eod("QQQ", y) for y in range(2020, 2027)])
ch = ch[ch.right == "C"]
G = dict(tuple(ch.groupby("date")))
sess = pd.DatetimeIndex(sorted(G))


def put_ret(d, n, m):
    """Short call P&L per $1 of IWM notional over d..n, or nan."""
    d0 = sess[sess <= pd.Timestamp(d)][-1]
    n0 = sess[sess <= pd.Timestamp(n)][-1]
    s0, s1 = px.asof(d0), px.asof(n0)
    c = G[d0]
    c = c[(c.expiration >= n0) & (c.bid > 0)]
    if c.empty:
        return np.nan
    c = c[c.expiration == c.expiration.min()]
    k = c.iloc[(c.strike - m * s0).abs().argmin()]
    if k.expiration <= n0:
        v = max(s1 - k.strike, 0)
    else:
        e = G[n0]
        e = e[(e.expiration == k.expiration) & (e.strike == k.strike)]
        if e.empty:   # no closing quote: skip the month (fillna(0) = unhedged), not intrinsic (ignores time value)
            return np.nan
        v = e.ask.iloc[0]
    return (k.bid - v) / s0


iwm = pd.Series({m["date"]: px.asof(pd.Timestamp(m["ndate"])) / px.asof(pd.Timestamp(m["date"])) - 1 for m in M})
P = {mm: pd.Series({m["date"]: put_ret(m["date"], m["ndate"], mm) for m in M}) for mm in (1.0, 1.05)}
for mm, p in P.items():
    print(f"call m {mm}: months {p.notna().sum()}/{len(p)}, mean P&L {p.mean() * 100:+.2f}%/month of notional (short QQQ {-iwm.mean() * 100:+.2f}%)", flush=True)


def show(nm, r):
    r = r.copy()
    r.index = pd.to_datetime(r.index)
    out = []
    for sl in (slice(None), slice(None, "2022-12-31"), slice("2023-01-01", None)):
        rr = r[sl]   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
        st = stats(pd.concat([pd.Series(1.0, [rr.index[0] - pd.DateOffset(months=1)]), (1 + rr).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:18s} {' | '.join(out)}", flush=True)


show("no hedge", base)
for h in (0.5, 1.0):
    show(f"short h {h}", base - h * off * (iwm + 0.005 / 12))
    for mm, p in P.items():
        show(f"call {mm} h {h}", base + h * off * p.fillna(0))
print("[2020+ | to 2022 | 2023+] cagr / monthly sharpe / max dd (monthly)")
