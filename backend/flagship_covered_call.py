"""Covered call on the flagship's picks (user 2026-12-24: sell calls on shares the techniques hold, find the best expiration).
Same picks and months as flagship_atm_options.py (trace 2022-09+). OptionSnapshot (atm_iv) was emptied (3 rows on
2026-12-24), so implied vol = 30-session realized vol up to formation x IVX (env, 1.0 / 1.25 / 1.5): every pick counts,
optionable or not (an upper bound: many small caps list no options). Each pick is held for its month;
sell 1 call per 100 shares, strike at delta 0.50 (at the money) / 0.30 / 0.20, expiration 7 / 14 days (re-sold until the
month ends, the last one cut to end with the month) or the whole month. FRICTIONLESS UPPER BOUND: Black-Scholes at the
formation-day IV, no spread, settled at intrinsic on its expiry close. If a variant loses here it is dead.
Prices are Candle closes (dividend-adjusted; small caps rarely pay). FLAGSHIP_JSON overrides the trace path (a worktree's .data may be root-owned and empty).
  deck-stack exec backend -- env IVX=1.25 FLAGSHIP_JSON=/app/engine/.cache/flagship_history.json python flagship_covered_call.py"""
import json
import math
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np
import pandas as pd
from statistics import NormalDist
from flagship_atm_options import R, load_close

norm = NormalDist()
DELTAS = [0.50, 0.30, 0.20]
EXPIRIES = [7, 14, 0]          # calendar days; 0 = the whole month


def call(S, K, sig, T):
    d1 = (math.log(S / K) + (R + sig * sig / 2) * T) / (sig * math.sqrt(T))
    return S * norm.cdf(d1) - K * math.exp(-R * T) * norm.cdf(d1 - sig * math.sqrt(T))


def strike(S, sig, T, delta):
    return S * math.exp((R + sig * sig / 2) * T - norm.inv_cdf(delta) * sig * math.sqrt(T))


def main():
    fj = json.load(open(os.environ.get("FLAGSHIP_JSON", "/app/.data/studies/flagship_history.json")))
    months = [m for m in fj.get("months", []) if m.get("date", "") >= "2022-08-01"]
    seq = [(pd.Timestamp(a["date"]), pd.Timestamp(b["date"]), [p["ticker"] for p in a.get("picks", []) if p.get("ticker")])
           for a, b in zip(months, months[1:])]
    close = load_close({t for *_, ts in seq for t in ts})
    end = max(s.index.max() for s in close.values())
    seq = [x for x in seq if x[1] <= end and x[2]]
    ivx = float(os.environ.get("IVX", 1.25))

    def spot(tk, d):
        s = close[tk]; p = s.index.searchsorted(d, side="right") - 1
        return float(s.iloc[p]) if p >= 0 else None

    def iv_at(tk, d):   # point in time: realized vol of the 30 sessions up to d
        r = np.log(close[tk][close[tk].index <= d]).diff().iloc[-30:]
        return r.std() * math.sqrt(252) * ivx if r.count() >= 20 and r.std() > 0 else None

    keys = [(dl, e) for dl in DELTAS for e in EXPIRIES]
    rows = []
    for d0, d1, tks in seq:
        for tk in tks:
            if tk not in close:
                continue
            s0, s1, sig = spot(tk, d0), spot(tk, d1), iv_at(tk, d0)
            if not s0 or not s1 or not sig:
                continue
            r = {"d0": d0, "tk": tk, "iv": sig, "stock": s1 / s0 - 1}
            for dl, e in keys:
                pnl, t = 0.0, d0
                while t < d1:   # sell, settle at expiry, sell the next one
                    te = min(t + pd.Timedelta(days=e), d1) if e else d1
                    st = spot(tk, t); T = max((te - t).days, 1) / 365
                    K = strike(st, sig, T, dl)
                    pnl += call(st, K, sig, T) - max(spot(tk, te) - K, 0)
                    t = te
                r[(dl, e)] = r["stock"] + pnl / s0
            rows.append(r)
    df = pd.DataFrame(rows)
    cols = ["stock"] + keys
    m = df.groupby("d0")[cols].mean()
    lab = lambda c: "no call" if c == "stock" else f"delta {c[0]:.2f} " + (f"{c[1]}d" if c[1] else "monthly")

    def stat(r):
        eq = (1 + r).cumprod(); yrs = len(r) / 12
        return (f"total {(eq.iloc[-1] - 1) * 100:8.0f}%  CAGR {(eq.iloc[-1] ** (1 / yrs) - 1) * 100:6.1f}  Sharpe {r.mean() / r.std() * math.sqrt(12):5.2f}"
                f"  DD {(eq / eq.cummax() - 1).min() * 100:6.1f}  best3 mo {r.nlargest(3).sum() * 100:6.1f}  worst3 mo {r.nsmallest(3).sum() * 100:6.1f}")
    print(f"IVX {ivx}  flagship picks {len(df)}, months {len(m)}, {m.index[0].date()}..{m.index[-1].date()}, median IV {df.iv.median() * 100:.0f}%")
    for c in cols:
        print(f"{lab(c):>20}  {stat(m[c])}")
    print("\nper-pick return %: median, win %, share of the summed return from the best 5% of picks")
    for c in cols:
        x = df[c].sort_values()
        print(f"{lab(c):>20}  median {x.median() * 100:6.2f}  win {(x > 0).mean() * 100:4.0f}  top-5% share {x.iloc[-max(1, len(x) // 20):].sum() / x.sum() * 100:6.0f}%")
    print("\nCAGR % by half: 2022-09..2024-08, 2024-09 on")
    h = m.index >= "2024-09-01"
    for c in cols:
        print(f"{lab(c):>20}  " + "  ".join(f"{((1 + m[c][s]).prod() ** (12 / s.sum()) - 1) * 100:7.1f}" for s in (~h, h)))


if __name__ == "__main__":
    main()
