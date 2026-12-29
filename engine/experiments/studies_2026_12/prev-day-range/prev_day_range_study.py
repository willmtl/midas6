#!/usr/bin/env python3
"""Does the previous day's range change the odds of the day's direction?

Usage: prev_day_range_study.py daily.json [hourly.json]
Inputs are raw Yahoo v8 chart responses (1d and 1h). Prices are split-adjusted, not dividend-adjusted.

Every tradable table uses only what was known at the decision time, and scores the move from that
time to the close. The "hindsight" table labels the day after it ended, so it is descriptive only.
"""
import json, sys
import numpy as np
import pandas as pd


def load_yahoo(path):
    r = json.load(open(path))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    idx = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=idx).dropna()
    return df[~df.index.duplicated()].sort_index()


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def add_prior(d):
    d = d.copy()
    d["pdh"], d["pdl"] = d.high.shift(1), d.low.shift(1)
    return d.dropna()


def open_state(o, pdh, pdl):
    return "above" if o > pdh else "below" if o < pdl else "inside"


def path_state(last, hi, lo, pdh, pdl):
    """State at a checkpoint from the running high/low and last price."""
    up, dn = hi > pdh, lo < pdl
    if up and dn:
        return "broke both"
    if up:
        return "broke high, holding above" if last > pdh else "broke high, back inside"
    if dn:
        return "broke low, holding below" if last < pdl else "broke low, back inside"
    return "stayed inside"


def summarize(df, by, ret):
    rows = []
    for k, g in [("ALL", df)] + list(df.groupby(by)):
        n, w = len(g), int((g[ret] > 0).sum())
        lo, hi = wilson(w, n)
        rows.append({"state": k if isinstance(k, str) else " | ".join(map(str, k)), "n": n,
                     "up%": 100 * w / n, "ci_lo": 100 * lo, "ci_hi": 100 * hi,
                     "mean%": 100 * g[ret].mean(), "median%": 100 * g[ret].median()})
    return pd.DataFrame(rows).round(2)


def daily_tables(d):
    d = add_prior(d)
    d["oc"] = d.close / d.open - 1
    d["open_state"] = [open_state(*x) for x in zip(d.open, d.pdh, d.pdl)]
    d["day_type"] = [path_state(*x) for x in zip(d.close, d.high, d.low, d.pdh, d.pdl)]
    return d


def hourly_table(h, d):
    """One row per day and checkpoint. The prior range comes from the daily bars."""
    d = add_prior(d)
    lv = {ts.date(): (r.pdh, r.pdl) for ts, r in d.iterrows()}
    out = []
    for day, g in h.groupby(h.index.date):
        if day not in lv or len(g) < 7:      # skips half days and partial sessions
            continue
        g = g.iloc[:7]
        pdh, pdl = lv[day]
        o, close = g.open.iloc[0], g.close.iloc[-1]
        for i in range(1, 6):                # after 1..5 hourly bars: 10:30 .. 14:30
            s, last = g.iloc[:i], g.close.iloc[i - 1]
            t = (g.index[0] + pd.Timedelta(hours=i)).strftime("%H:%M")
            out.append({"day": pd.Timestamp(day), "t": t,
                        "state": path_state(last, s.high.max(), s.low.min(), pdh, pdl),
                        "morning": "up" if last > o else "down",
                        "rest": close / last - 1,
                        "same_dir": float(np.sign(close - o) == np.sign(last - o))})
    return pd.DataFrame(out)


def main(argv):
    pd.set_option("display.width", 200)
    daily = load_yahoo(argv[0])
    d = daily_tables(daily)
    print("DAILY", d.index[0].date(), "to", d.index[-1].date(), len(d))
    print("\n[tradable at the open] open vs prior range -> open-to-close\n", summarize(d, "open_state", "oc"))
    era = pd.cut(d.index.year, [0, 2009, 2019, 2100], labels=["to 2009", "2010-19", "2020+"])
    for e in era.categories:
        print("\n era", e, "\n", summarize(d[era == e], "open_state", "oc"))
    print("\n[hindsight] how the day ended vs prior range -> open-to-close\n", summarize(d, "day_type", "oc"))
    i = d[d.open_state == "inside"]
    for name, hit, back in (("high", i.high > i.pdh, i.close <= i.pdh), ("low", i.low < i.pdl, i.close >= i.pdl)):
        k, n = int((hit & back).sum()), int(hit.sum())
        print(f"\nopened inside, traded through prior {name}: {n} of {len(i)}; closed back inside or beyond the other side "
              f"{100*k/n:.1f}% CI {100*wilson(k,n)[0]:.1f}-{100*wilson(k,n)[1]:.1f}")
    if len(argv) > 1:
        t = hourly_table(load_yahoo(argv[1]), daily)
        print("\nHOURLY", t.day.min().date(), "to", t.day.max().date(), t.day.nunique(), "days")
        for c, g in t.groupby("t"):
            print(f"\n[tradable at {c}] -> checkpoint to close\n", summarize(g, "state", "rest"))
            print(" with morning direction\n", summarize(g, ["state", "morning"], "rest"))
            print(" chance the day closes on the side of its open it is on now\n",
                  g.groupby("state").same_dir.agg(["size", "mean"]).round(3))


if __name__ == "__main__":
    main(sys.argv[1:])
