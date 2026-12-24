"""Round 4 of the month-seasonality study: is "hold T-bills in Feb / Jun / Sep when the index closed the prior month
below its 10-month MA" tradable? Checks: (1) execution timing — decide on the penultimate close, or trade at the
next open, instead of the same close; (2) 5 bp per switch; (3) MA length 6-14; (4) all 220 three-month sets ranked
IS 1950-89 vs OOS 1990+ (is picking months persistent, or is any 3-month set in a downtrend as good?); (5) other
markets never used to pick the months. Cash = 3-month T-bill (^IRX).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/month_seasonality4.py"""
import os
from itertools import combinations
import numpy as np
import pandas as pd
import yfinance as yf
from engine.experiments.month_seasonality import say, lines

OUT = "engine/reports/month_seasonality4.md"
CUT = pd.Timestamp.now("America/New_York").normalize().tz_localize(None).replace(day=1)
BAD, COST = (2, 6, 9), 0.0005


def daily(tk, start):
    d = yf.download(tk, start=start, auto_adjust=True, progress=False)
    d = d[d.index < CUT]
    return d["Close"].squeeze(), d["Open"].squeeze()


def block(t):
    say(); say("=" * 110); say(t); say("=" * 110)


irx = daily("^IRX", "1960-01-01")[0].resample("ME").last()


def frame(close, ma=10, sig="close", opn=None):
    """One row per month-end: below (signal known when the trade is made), nxt (return of the month the trade
    covers), nmonth (that month), cash. sig: close = decide and trade at the month's last close; prev = decide on
    the penultimate close, trade at the last close; open = decide at the last close, trade at the next open."""
    me = close.resample("ME").last()
    if sig == "open":
        first_open = opn.groupby(opn.index.to_period("M")).first()
        first_open.index = first_open.index.to_timestamp("M")
        nxt = first_open.shift(-2) / first_open.shift(-1) - 1   # first open of next month -> first open after it
    else:
        nxt = me.shift(-1) / me - 1
    if sig == "prev":
        pen = close.groupby(close.index.to_period("M")).nth(-2)
        pen.index = pen.index.to_period("M").to_timestamp("M")
        ref = me.shift(1).rolling(ma - 1).sum()
        below = pen.reindex(me.index) < (ref + pen.reindex(me.index)) / ma
    else:
        below = me < me.rolling(ma).mean()
    df = pd.DataFrame({"below": below, "nxt": nxt, "nmonth": (me.index + pd.offsets.MonthEnd(1)).month,
                       "cash": (irx.reindex(me.index).ffill() / 100 / 12).fillna(0)}, index=me.index)
    return df.dropna(subset=["nxt"]).iloc[ma:]


def perf(df, skip, cost=0.0):
    skip = np.asarray(skip)
    r = np.where(skip, df.cash, df.nxt)
    sw = np.abs(np.diff(np.r_[0, skip.astype(int)]))
    r = r - sw * cost
    eq = np.cumprod(1 + r)
    return dict(cagr=eq[-1] ** (12 / len(r)) - 1, dd=(eq / np.maximum(np.maximum.accumulate(eq), 1) - 1).min(),
                sw=sw.sum() / (len(r) / 12), inm=1 - skip.mean())


def line(tag, p, bh=None):
    x = f" excess={(p['cagr'] - bh['cagr']) * 100:+.2f}pts" if bh else ""
    return f"{tag:<44} CAGR={p['cagr']:+.2%} maxDD={p['dd']:.1%} inMkt={p['inm']:.0%} switches/yr={p['sw']:.1f}{x}"


def rule(df, months=BAD):
    return (df.below & df.nmonth.isin(months)).values


gc, go = daily("^GSPC", "1927-01-01")
sc, so = daily("SPY", "1993-01-01")

block("1. Execution timing and 5 bp per switch, Feb/Jun/Sep-below rule")
for name, close, opn, a, b in (("^GSPC OOS 1990+", gc, go, "1990", "2100"), ("SPY TR 1993+", sc, so, "1993", "2100")):
    say(f"-- {name}")
    for sig in ("close", "prev", "open"):
        if sig == "open" and name.startswith("^GSPC"):
            continue   # ^GSPC opens are unreliable before the 1980s; SPY carries the open test
        df = frame(close, sig=sig, opn=opn).loc[a:b]
        bh = perf(df, np.zeros(len(df), bool))
        say(line(f"buy&hold ({sig})", bh))
        say(line(f"rule, signal={sig}, 0 bp", perf(df, rule(df)), bh))
        say(line(f"rule, signal={sig}, 5 bp/switch", perf(df, rule(df), COST), bh))
        say(line(f"rule, signal={sig}, 25 bp/switch", perf(df, rule(df), 0.0025), bh))

block("2. MA length robustness (signal=close, 5 bp)")
for ma in (6, 8, 9, 10, 11, 12, 14):
    out = []
    for close, a, b in ((gc, "1950", "1989"), (gc, "1990", "2100"), (sc, "1993", "2100")):
        df = frame(close, ma).loc[a:b]
        bh = perf(df, np.zeros(len(df), bool))
        p = perf(df, rule(df), COST)
        out.append(f"{(p['cagr'] - bh['cagr']) * 100:+.2f}pts DD {p['dd']:.0%} vs {bh['dd']:.0%}")
    say(f"MA {ma:>2}m: IS {out[0]} | OOS {out[1]} | SPY {out[2]}")

block("3. All 220 three-month sets, 'skip the set when below MA': is the IS pick persistent?")
fi, fo = frame(gc).loc["1950":"1989"], frame(gc).loc["1990":]
bi, bo = perf(fi, np.zeros(len(fi), bool)), perf(fo, np.zeros(len(fo), bool))
rows = []
for s in combinations(range(1, 13), 3):
    rows.append((s, perf(fi, rule(fi, s), COST)["cagr"] - bi["cagr"], perf(fo, rule(fo, s), COST)["cagr"] - bo["cagr"]))
t = pd.DataFrame(rows, columns=["set", "is_x", "oos_x"])
t["is_rank"], t["oos_rank"] = t.is_x.rank(ascending=False), t.oos_x.rank(ascending=False)
say(f"rank correlation IS vs OOS excess across 220 sets: {t.is_x.rank().corr(t.oos_x.rank()):+.2f}")
say(f"OOS excess: median set {t.oos_x.median() * 100:+.2f}pts, share of sets > 0: {(t.oos_x > 0).mean():.0%}")
me = t[t.set == BAD].iloc[0]
say(f"Feb/Jun/Sep: IS rank {me.is_rank:.0f}/220 ({me.is_x * 100:+.2f}pts), OOS rank {me.oos_rank:.0f}/220 ({me.oos_x * 100:+.2f}pts)")
top = t.nsmallest(10, "is_rank")
say(f"IS top-10 sets: mean OOS excess {top.oos_x.mean() * 100:+.2f}pts, OOS ranks {sorted(top.oos_rank.astype(int).tolist())}")
say("IS top 10 -> OOS: " + "  ".join(f"{'/'.join(str(m) for m in s)} {o * 100:+.2f}" for s, o in zip(top.set, top.oos_x)))
bot = t.nlargest(10, "is_rank")
say(f"IS bottom-10 sets: mean OOS excess {bot.oos_x.mean() * 100:+.2f}pts")
say(f"per-month membership effect OOS (mean excess of sets containing month m minus not):")
say("  " + "  ".join(f"{m}:{(t[t.set.apply(lambda s: m in s)].oos_x.mean() - t[t.set.apply(lambda s: m not in s)].oos_x.mean()) * 100:+.2f}"
                     for m in range(1, 13)))

block("4. Other markets (never used to pick the months), signal=close, 5 bp, own 10m MA")
for tk, start in (("^IXIC", "1971-01-01"), ("^DJI", "1992-01-01"), ("QQQ", "1999-01-01"), ("IWM", "2000-06-01"),
                  ("EFA", "2001-09-01"), ("EWJ", "1996-04-01"), ("EWG", "1996-04-01"), ("^FTSE", "1984-01-01"),
                  ("^N225", "1965-01-01"), ("^GDAXI", "1988-01-01")):
    c, _ = daily(tk, start)
    df = frame(c)
    bh = perf(df, np.zeros(len(df), bool))
    p = perf(df, rule(df), COST)
    tf = perf(df, df.below.values, COST)
    sk = df.nxt[rule(df)]
    say(f"{tk:<7} {df.index[0]:%Y}+ B&H {bh['cagr']:+.2%}/{bh['dd']:.0%} | rule {p['cagr']:+.2%}/{p['dd']:.0%} "
        f"excess {(p['cagr'] - bh['cagr']) * 100:+.2f} | trend filter {tf['cagr']:+.2%}/{tf['dd']:.0%} | skipped n={len(sk)} "
        f"down={(sk < 0).mean():.0%} mean={sk.mean() * 100:+.2f}%")


block("5. Every flagged month, SPY TR 1993+ (signal=close): the months the rule sat in T-bills")
S = frame(sc)
f = S[S.below & S.nmonth.isin(BAD)]
say("  ".join(f"{(d + pd.offsets.MonthEnd(1)):%Y-%m} {r * 100:+.1f}%" for d, r in f.nxt.items()))
say(f"n={len(f)} down={(f.nxt < 0).mean():.0%} mean={f.nxt.mean() * 100:+.2f}% median={f.nxt.median() * 100:+.2f}% "
    f"best={f.nxt.max() * 100:+.1f}% worst={f.nxt.min() * 100:+.1f}%")
_tmp = str(OUT) + ".tmp"
open(_tmp, "w").write("```text\n" + "\n".join(lines) + "\n```\n")
os.replace(_tmp, OUT)
