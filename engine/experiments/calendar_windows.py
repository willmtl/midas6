#!/usr/bin/env python3
"""CALENDAR WINDOWS: popular seasonal claims, and do they depend on whether the days/weeks before went up or down?

Claims: Santa Claus rally (last 5 Dec + first 2 Jan days), turn of month (last + first 3), Halloween (Nov-Apr),
first day of July, January small caps (Russell 2000 vs S&P, first 15 Jan days). Extra windows: pre-holiday day,
Thanksgiving (Wed + Fri), first day of quarter, OPEX week, week after quarterly triple witching (and its first day), Dec triple witching
week, pre-election year, last day of year, January barometer (first 5 days -> rest of year).

Every window return is compared with a baseline: the mean forward return of the same length from ALL days, and for
the conditional rows, from all days whose prior k-day return had the same sign (short-term reversal exists on any
day, so a "down week before" effect only counts if it beats down-week days in general).
Price indices from yfinance (no dividends; ^GSPC 1950+, ^IXIC 1971+, ^RUT 1987+). Eras 1950-92 / 1993-2008 / 2009+.
Standalone book: hold the index only inside the window, cash at 0% otherwise.

  deck-stack exec backend -- python -u engine/experiments/calendar_windows.py
"""
import os
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf

px = yf.download(["^GSPC", "^IXIC", "^RUT"], start="1950-01-01", auto_adjust=True, progress=False)["Close"]
ERAS = (("1950-92", 1950, 1992), ("1993-08", 1993, 2008), ("2009+", 2009, 2100))
LATE = int(os.environ.get("LATE", 1993))  # split year for the prior-move rows; LATE=2021 also adds a 2021+ era
if LATE != 1993:
    ERAS += ((f"{LATE}+", LATE, 2100),)


def last_n(idx, mask, n):
    """Positions of the last n trading days where mask holds, per group already filtered by caller."""
    return np.flatnonzero(mask)[-n:]


def events(idx, name):
    """(entry_pos, exit_pos): buy at close of entry, sell at close of exit."""
    d = pd.Series(np.arange(len(idx)), idx)
    ym = d.groupby([idx.year, idx.month])
    first, last = ym.first(), ym.last()
    out = []
    if name == "santa":
        for y in sorted(set(idx.year)):
            dec, jan = d[(idx.year == y) & (idx.month == 12)], d[(idx.year == y + 1) & (idx.month == 1)]
            if len(dec) > 6 and len(jan) > 2:
                out.append((dec.iloc[-6], jan.iloc[1]))
    elif name == "turn_of_month":
        for (y, m), p in last.items():
            if p + 3 < len(idx) and idx[p + 3].month != m:
                out.append((p - 1, p + 3))
    elif name == "halloween":
        for y in sorted(set(idx.year)):
            if (y, 10) in last and (y + 1, 4) in last:
                out.append((last[(y, 10)], last[(y + 1, 4)]))
    elif name == "july_1":
        out = [(first[(y, 7)] - 1, first[(y, 7)]) for (y, m) in first.index if m == 7 and first[(y, 7)] > 0]
    elif name == "quarter_day1":
        out = [(p - 1, p) for (y, m), p in first.items() if m in (1, 4, 7, 10) and p > 0]
    elif name == "last_day_year":
        out = [(p - 1, p) for (y, m), p in last.items() if m == 12 and p > 0 and p + 1 < len(idx)]  # skip a partial last December
    elif name == "pre_holiday":
        # a weekday with no trading = holiday; the session before it is the pre-holiday day
        bd = pd.bdate_range(idx[0], idx[-1])
        hol = bd.difference(idx)
        for h in hol:
            p = idx.searchsorted(h) - 1
            if p > 0 and (not out or out[-1][1] != p):
                out.append((p - 1, p))
    elif name == "thanksgiving":
        for y in sorted(set(idx.year)):
            nov = pd.date_range(f"{y}-11-01", f"{y}-11-30")
            tg = nov[nov.weekday == 3][3]
            p = idx.searchsorted(tg)  # first session after Thanksgiving (Friday)
            if 2 <= p < len(idx) and idx[p] > tg:
                out.append((p - 2, p))
    elif name in ("opex_week", "post_witching_week", "post_witching_day", "dec_witching_week"):
        for (y, m), p0 in first.items():
            days = pd.date_range(f"{y}-{m:02d}-01", periods=21)
            fri3 = days[days.weekday == 4][2]
            p = idx.searchsorted(fri3)
            if p >= len(idx) or idx[p] != fri3:
                p -= 1  # Good Friday etc.: Thursday expiry
            if name == "opex_week" and p >= 5:
                out.append((p - 5, p))
            elif name == "post_witching_week" and m in (3, 6, 9, 12) and p + 5 < len(idx):
                out.append((p, p + 5))
            elif name == "post_witching_day" and m in (3, 6, 9, 12) and p + 1 < len(idx):
                out.append((p, p + 1))
            elif name == "dec_witching_week" and m == 12 and p >= 5:
                out.append((p - 5, p))
    elif name == "pre_election_year":
        out = [(last[(y - 1, 12)], last[(y, 12)]) for (y, m) in last.index if m == 12 and y % 4 == 3 and (y - 1, 12) in last]
    elif name == "jan_first15":
        for y in sorted(set(idx.year)):
            jan = d[(idx.year == y) & (idx.month == 1)]
            if len(jan) > 15 and jan.iloc[0] > 0:
                out.append((jan.iloc[0] - 1, jan.iloc[14]))
    return [(a, b) for a, b in out if a >= 21 and b < len(idx)]


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan


def study(s, name, lab, rows):
    s = s.dropna()
    idx, c = s.index, s.values
    ev = events(idx, name)
    if len(ev) < 8:
        return
    h = int(np.median([b - a for a, b in ev]))
    fwd = pd.Series(c, idx).shift(-h) / c - 1  # baseline: same-length forward return from every day
    ent = np.array([a for a, _ in ev]); ext = np.array([b for _, b in ev])
    r = c[ext] / c[ent] - 1
    yrs = idx[ent].year
    base = fwd.mean()
    ex = r - base
    eras = []
    for en, y0, y1 in ERAS:
        m = (yrs >= y0) & (yrs <= y1)
        bm = fwd[(idx.year >= y0) & (idx.year <= y1)].mean()
        eras.append(f"{en} {((r[m]-bm).mean()*100):+5.2f} t{tstat(r[m]-bm):4.1f} (n{m.sum()})" if m.sum() >= 5 else f"{en}   n/a     ")
    # standalone book: hold only inside windows
    dr = pd.Series(c, idx).pct_change().fillna(0).values
    inw = np.zeros(len(c), bool)
    for a, b in ev:
        inw[a + 1:b + 1] = True
    book = np.where(inw, dr, 0)
    shp = book.mean() / book.std() * np.sqrt(252); bh = dr.mean() / dr.std() * np.sqrt(252)
    rows.append(f"{name:19s} {lab:6s} h{h:<3d} n{len(r):<4d} mean {r.mean()*100:+6.2f}% win {np.mean(r>0):4.0%} "
                f"base {base*100:+5.2f}% excess {ex.mean()*100:+5.2f} t {tstat(ex):4.1f} | " + "  ".join(eras) +
                f" | book exp {inw.mean():4.0%} Sharpe {shp:4.2f} (B&H {bh:4.2f})")
    # conditioning on the prior k days (user question: did the day/week/month before go down or up?)
    for k in (1, 5, 20):
        prior = c[ent] / c[ent - k] - 1
        allprior = pd.Series(c, idx) / pd.Series(c, idx).shift(k) - 1
        for sgn, m in (("down", prior < 0), ("up", prior >= 0)):
            if m.sum() < 5:
                continue
            bmask = (allprior < 0) if sgn == "down" else (allprior >= 0)
            bb = fwd[bmask].mean()
            e2 = r[m] - bb
            late = m & (yrs >= LATE)
            bl = fwd[bmask & (idx.year >= LATE)].mean()
            rows.append(f"    prior {k:2d}d {sgn:4s} n{m.sum():<4d} mean {r[m].mean()*100:+6.2f}% win {np.mean(r[m]>0):4.0%} "
                        f"base {bb*100:+5.2f}% excess {e2.mean()*100:+5.2f} t {tstat(e2):4.1f} | {LATE}+ n{late.sum():<3d} "
                        f"excess {(r[late]-bl).mean()*100 if late.sum() else np.nan:+5.2f} t {tstat(r[late]-bl):4.1f}")


WIN = ["santa", "turn_of_month", "halloween", "july_1", "pre_holiday", "thanksgiving", "quarter_day1", "last_day_year",
       "opex_week", "post_witching_week", "post_witching_day", "dec_witching_week", "pre_election_year"]
rows = []
for name in WIN:
    for tk, lab in (("^GSPC", "SPX"), ("^IXIC", "NDQ"), ("^RUT", "RUT")):
        study(px[tk], name, lab, rows)
# January small caps: Russell 2000 relative to S&P 500 (ratio series)
study((px["^RUT"] / px["^GSPC"]), "jan_first15", "RUT/SP", rows)
study(px["^RUT"], "jan_first15", "RUT", rows)
print("\n".join(rows))

# January barometer: first 5 sessions of January sign -> rest of year (Feb..Dec close)
print("\nJANUARY BAROMETER, SPX: first 5 sessions -> rest of year (5th Jan session close to Dec close)")
s = px["^GSPC"].dropna()
res = []
for y in range(1951, 2026):
    yr = s[s.index.year == y]
    prev = s[s.index.year == y - 1].iloc[-1]
    f5 = yr.iloc[4] / prev - 1
    res.append((y, f5, yr.iloc[-1] / yr.iloc[4] - 1))
b = pd.DataFrame(res, columns=["y", "f5", "rest"]).set_index("y")
for en, y0, y1 in (("all", 1951, 2025),) + ERAS:
    q = b.loc[y0:y1]
    up, dn = q[q.f5 >= 0].rest, q[q.f5 < 0].rest
    print(f"  {en:8s} up n{len(up):<3d} rest {up.mean()*100:+5.1f}% win {np.mean(up>0):4.0%} | down n{len(dn):<3d} "
          f"rest {dn.mean()*100:+5.1f}% win {np.mean(dn>0):4.0%} | diff t "
          f"{(up.mean()-dn.mean())/np.sqrt(up.var()/len(up)+dn.var()/len(dn)):.1f}")
