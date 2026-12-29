#!/usr/bin/env python3
"""Re-run the checkpoint test on 5-minute bars, 2016 to Oct 2026, split into periods.

Usage: long_sample_check.py <dir with QQQ_5min.csv, TQQQ_5min.csv, TQQQ_5min_new.csv> <yahoo hourly.json> <yahoo daily.json>
QQQ is used to Feb 2023. After that the file only has TQQQ, which is compared with TQQQ's OWN prior
high/low, with moves divided by 3. Data: github.com/weijunZhou02/ORB-backtesting-on-TQQQ
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from prev_day_range_study import path_state, wilson, load_yahoo, hourly_table

TIMES = ["10:00", "10:30", "11:30", "12:30", "13:30", "14:30"]


def is_half(d):
    if (d.month, d.day) in ((12, 24), (7, 3)):
        return True
    return d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29   # day after Thanksgiving


def table(path, lev=1):
    b = pd.read_csv(path, parse_dates=["timestamp"]).set_index("timestamp").between_time("09:30", "15:55")
    out, prev = [], None
    for day, g in b.groupby(b.index.normalize()):
        half = is_half(day) or len(g) < 60
        if half:
            g = g.between_time("09:30", "12:55")
        if g.empty:
            continue
        if prev and not half and (day - prev[2]).days <= 5:
            pdh, pdl, _ = prev
            o, close = g.Open.iloc[0], g.Close.iloc[-1]
            H, L = g.High.max(), g.Low.min()
            for t in TIMES:
                s = g[g.index < day + pd.Timedelta(t + ":00")]
                last = s.Close.iloc[-1]
                out.append({"day": day, "t": t, "open_in": pdl <= o <= pdh,
                            "state": path_state(last, s.High.max(), s.Low.min(), pdh, pdl),
                            "morning": "up" if last > o else "down", "rest": (close / last - 1) / lev,
                            "same_dir": float(np.sign(close - o) == np.sign(last - o)),
                            "held": H <= pdh and L >= pdl, "close_in": pdl <= close <= pdh,
                            "move": abs(last / o - 1) / lev})
        prev = (g.High.max(), g.Low.min(), day)
    return pd.DataFrame(out)


def show(name, df, t):
    g = df[df.t == t]
    print(f"\n{name} {t}  days={g.day.nunique()}  {g.day.min().date()}..{g.day.max().date()}")
    base = g.rest.gt(0).mean()
    for s, x in [("ALL", g)] + list(g.groupby("state")):
        n, k = len(x), int((x.rest > 0).sum())
        lo, hi = wilson(k, n)
        se = x.rest.std() / np.sqrt(n)
        print(f"  {s:28s} n={n:5d} rest-up {100*k/n:5.1f}% ({100*lo:4.1f}-{100*hi:4.1f}) mean {100*x.rest.mean():+.3f}% t={x.rest.mean()/se:+.2f} "
              f"closes on current side of open {100*x.same_dir.mean():.1f}%")


def main(a):
    d = Path(a[0])
    q, tq, tn = table(d / "QQQ_5min.csv"), table(d / "TQQQ_5min.csv", 3), table(d / "TQQQ_5min_new.csv", 3)
    m = q.merge(tq, on=["day", "t"], suffixes=("", "_t"))
    print("TQQQ vs QQQ overlap: same state %.1f%%, same rest-of-day sign %.1f%%" % (
        100 * (m.state == m.state_t).mean(), 100 * ((m.rest > 0) == (m.rest_t > 0)).mean()))
    y = hourly_table(load_yahoo(a[1]), load_yahoo(a[2]))
    y["day"] = pd.to_datetime(y.day)
    m = y.merge(tn, on=["day", "t"], suffixes=("", "_t"))
    print("TQQQ file vs Yahoo QQQ hourly overlap: same state %.1f%%, same sign %.1f%%, days %d" % (
        100 * (m.state == m.state_t).mean(), 100 * ((m.rest > 0) == (m.rest_t > 0)).mean(), m.day.nunique()))
    full = pd.concat([q, tn], ignore_index=True)
    for t in TIMES:
        show("FULL", full, t)
    for t in ("10:30", "12:30"):
        show("QQQ to Feb 2023", q, t); show("TQQQ/3 after", tn, t)
    print("\n'broke high, back inside' at 10:30, by year")
    x = full[(full.t == "10:30")]
    for yr, g in x.groupby(x.day.dt.year):
        s = g[g.state == "broke high, back inside"]
        print(yr, f"n={len(s):3d} rest-up {100*(s.rest>0).mean():.0f}% vs all days {100*(g.rest>0).mean():.0f}%")
    print("\nif still inside at time t: chance the range holds to the close, and chance of closing inside")
    for t, g in full[full.state == "stayed inside"].groupby("t"):
        print(t, f"n={len(g)} never breaks {100*g.held.mean():.1f}%  closes inside {100*g.close_in.mean():.1f}%")
    print("\ncloses on its current side of the open, matched on size of move so far (10:30)")
    x = x.copy(); x["state3"] = np.where(x.state == "stayed inside", "inside", np.where(x.state.str.contains("holding"), "outside", "other"))
    x["mv"] = pd.qcut(x.move, 4, labels=["smallest", "small", "big", "biggest"])
    print(x.pivot_table(index="mv", columns="state3", values="same_dir", aggfunc=["mean", "size"], observed=True).round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
