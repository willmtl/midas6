#!/usr/bin/env python3
"""ERA DECAY: do classic index signals still work in the retail era?

Question (user, 2026-12-16): long backtests mix in a market with far fewer retail traders; does an edge measured
1993+ still hold after zero commissions (Oct 2019), the 2020-21 retail boom and 0DTE options (2022+)?
Eras: A 1993-2008, B 2009-2019, C 2020+. yfinance total-return daily bars, SPY 1993+, QQQ 1999+, IWM 2000+.

Per signal and era: mean next-day return on signal days minus the era's mean day (bp), Welch t, n.
Trend timing: Sharpe of the timed book (cash at ^IRX) minus buy-and-hold Sharpe.
VRP: VIX (VXN for QQQ, RVX for IWM) minus the next 21 days' realised vol, vol points, share of months positive.
Break test: C vs A+B difference of the signal-day excess, Welch t.

Run in the backend container:
  deck-stack exec backend -- python -u engine/experiments/era_decay.py
"""
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf

ERAS = {"A 93-08": (1993, 2008), "B 09-19": (2009, 2019), "C 20-26": (2020, 2026)}
TICK = ["SPY", "QQQ", "IWM"]

raw = yf.download(TICK + ["^VIX", "^VXN", "^RVX", "^IRX"], start="1993-01-01", auto_adjust=True, progress=False)
C, O = raw["Close"], raw["Open"]
rf = (C["^IRX"].ffill() / 100 / 252).fillna(0)


def welch(a, b):
    a, b = a.dropna(), b.dropna()
    if len(a) < 5 or len(b) < 5:
        return np.nan, np.nan, len(a)
    d = a.mean() - b.mean()
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    return d * 1e4, d / se, len(a)


def era(s, y0, y1):
    return s[(s.index.year >= y0) & (s.index.year <= y1)]


def sharpe(r):
    r = r.dropna()
    return r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else np.nan


rows = []
for tk in TICK:
    c, o = C[tk].dropna(), O[tk].dropna()
    r = c.pct_change()
    nxt = r.shift(-1)                         # tomorrow's close-to-close, signal known at today's close
    on = o / c.shift(1) - 1                   # overnight
    intra = c / o - 1                         # open-to-close
    d = r.index
    rsi2_up = r.clip(lower=0).ewm(alpha=1 / 2).mean()
    rsi2_dn = (-r.clip(upper=0)).ewm(alpha=1 / 2).mean()
    rsi2 = 100 - 100 / (1 + rsi2_up / rsi2_dn)
    bdays = pd.Series(d, index=d)
    month = d.to_period("M")
    last_day = (bdays.groupby(month).transform("max") == bdays) & (month != month[-1])   # data end is not a month end
    first3 = bdays.groupby(month).cumcount() < 3
    gap = on
    # (name, signal mask, return series measured, baseline series)
    sig = [
        ("down day < -1% -> next day", r < -0.01, nxt, nxt),
        ("up day > +1% -> next day", r > 0.01, nxt, nxt),
        ("3 down days -> next day", (r < 0) & (r.shift(1) < 0) & (r.shift(2) < 0), nxt, nxt),
        ("RSI2 < 10 -> next day", rsi2 < 10, nxt, nxt),
        ("5d drop < -5% -> next 5d /5", c.pct_change(5) < -0.05, (c.shift(-5) / c - 1) / 5, (c.shift(-5) / c - 1) / 5),
        ("gap down < -0.5% -> open-to-close", gap < -0.005, intra, intra),
        ("gap up > +0.5% -> open-to-close", gap > 0.005, intra, intra),
        ("turn of month (last+first 3)", pd.Series(last_day.values | first3.values, index=d).shift(-1).fillna(False).astype(bool), nxt, nxt),
        ("Monday", pd.Series(d.dayofweek == 0, index=d), r, r),
        ("Nov-Apr (Halloween)", pd.Series(d.month.isin([11, 12, 1, 2, 3, 4]), index=d), r, r),
        ("overnight minus intraday", None, on, intra),
    ]
    for name, m, x, base in sig:
        rec = {"tk": tk, "signal": name}
        for en, (y0, y1) in ERAS.items():
            xe, be = era(x, y0, y1), era(base, y0, y1)
            if m is None:
                bp, t, n = welch(xe, be)
            else:
                me = era(m.reindex(x.index).fillna(False).astype(bool), y0, y1)
                bp, t, n = welch(xe[me], be)
            rec[en] = (bp, t / 5 ** .5 if name.startswith("5d") else t, n)   # overlapping 5d windows: t / sqrt(5) (rough)
        # break test: era C signal excess vs A+B signal excess
        if m is not None:
            mm = m.reindex(x.index).fillna(False).astype(bool)
            exc = x - x.groupby(x.index.year >= 2020).transform("mean")
            post = exc[mm & (exc.index.year >= 2020)]
            pre = exc[mm & (exc.index.year < 2020)]
            rec["break"] = welch(post, pre)[:2]
        else:
            g = on - intra
            rec["break"] = welch(g[g.index.year >= 2020], g[g.index.year < 2020])[:2]
        rows.append(rec)

    # lag-1 autocorrelation
    rec = {"tk": tk, "signal": "lag-1 autocorr (x100)"}
    for en, (y0, y1) in ERAS.items():
        re_ = era(r, y0, y1).dropna()
        rec[en] = (re_.autocorr() * 100, re_.autocorr() * np.sqrt(len(re_)), len(re_))
    rec["break"] = (np.nan, np.nan)
    rows.append(rec)

    # trend timing: Sharpe(timed) - Sharpe(B&H), cash earns ^IRX
    for nm, pos in [("SMA200 timing dSharpe", (c > c.rolling(200).mean())),
                    ("12m TSMOM timing dSharpe", (c / c.shift(252) - 1 > era(rf, 1900, 2100).rolling(252).sum().reindex(c.index)))]:
        p = pos.astype(float).shift(1)
        book = p * r + (1 - p) * rf.reindex(r.index)
        rec = {"tk": tk, "signal": nm}
        for en, (y0, y1) in ERAS.items():
            b, h = era(book, y0, y1), era(r, y0, y1)
            b = b[era(c.rolling(252).count(), y0, y1) >= 252]
            h = h.reindex(b.index)
            rec[en] = (sharpe(b) - sharpe(h), np.nan, len(b))
        rec["break"] = (np.nan, np.nan)
        rows.append(rec)

    # VRP: implied vol now minus realised vol over the next 21 days, sampled every 21 days
    ivk = {"QQQ": "^VXN", "IWM": "^RVX"}.get(tk, "^VIX")
    iv = C[ivk].reindex(c.index)
    rv = r.rolling(21).std().shift(-21) * np.sqrt(252) * 100
    vrp = (iv - rv).dropna().iloc[::21]
    rec = {"tk": tk, "signal": f"VRP vol pts (IV - next 21d RV) [{ivk[1:]}]"}
    for en, (y0, y1) in ERAS.items():
        v = era(vrp, y0, y1)
        rec[en] = (v.mean(), v.mean() / v.std() * np.sqrt(len(v)) if len(v) > 2 else np.nan, f"{(v > 0).mean():.0%}+")
    rec["break"] = (np.nan, np.nan)
    rows.append(rec)

print("ERA DECAY: excess bp vs era mean day (t) [n]; trend rows = Sharpe diff; VRP = vol pts (t) [share > 0]")
print(f"{'tk':4} {'signal':38} " + " ".join(f"{e:>22}" for e in ERAS) + f" {'C vs A+B (bp, t)':>18}")
for rec in rows:
    cells = []
    for en in ERAS:
        v, t, n = rec[en]
        if isinstance(v, float) and np.isnan(v):
            cells.append(f"{'-':>22}")
        elif isinstance(t, float) and np.isnan(t):
            cells.append(f"{v:>+10.2f}{'':6}[{n}]".rjust(22))
        else:
            cells.append(f"{v:+7.1f} ({t:+5.1f}) [{n}]".rjust(22))
    b = rec["break"]
    bs = "" if np.isnan(b[0]) else f"{b[0]:+7.1f} ({b[1]:+5.1f})"
    print(f"{rec['tk']:4} {rec['signal']:38} " + " ".join(cells) + f" {bs:>18}")
