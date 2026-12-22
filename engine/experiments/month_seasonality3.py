"""Round 3 of the month-seasonality study: is "September below the 10-month MA" a September effect or just the
trend filter? Calendar month x (above / below 10-month MA at the prior month-end), IS 1950-89 / OOS 1990+, then
strategies with 3-month T-bill (^IRX) as the cash return, on ^GSPC price 1950+ and SPY total return 1993+.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/month_seasonality3.py"""
import os
import numpy as np
import pandas as pd
import yfinance as yf
from engine.experiments.month_seasonality import say, lines, stats, fmt

OUT = "engine/reports/month_seasonality3.md"
IS, OOS = ("1950", "1989"), ("1990", "2100")
MN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def closes(tk, start):
    px = yf.download(tk, start=start, auto_adjust=True, progress=False)["Close"].squeeze()
    return px[px.index < pd.Timestamp.today().normalize().replace(day=1)].resample("ME").last()


def build(px, irx):
    df = pd.DataFrame({"r": px.pct_change()})
    df["below"] = px < px.rolling(10).mean()
    df["nxt"] = df.r.shift(-1)
    df["nmonth"] = (df.index + pd.offsets.MonthEnd(1)).month
    df["cash"] = (irx.reindex(df.index).ffill() / 100 / 12).fillna(0)   # next month's T-bill, known now
    return df.dropna(subset=["nxt"]).iloc[10:]


def block(t):
    say(); say("=" * 110); say(t); say("=" * 110)


irx = closes("^IRX", "1960-01-01")
G = build(closes("^GSPC", "1927-01-01"), irx)
S = build(closes("SPY", "1993-01-01"), irx)

block("1. Calendar month x trend (10-month MA): P(down) / P(<-5%) / mean of that month, IS | OOS")
say(f"{'':>5} {'above MA IS':>22} {'above MA OOS':>22} {'below MA IS':>22} {'below MA OOS':>22}")
cell = lambda d: f"n={len(d):>3} {(d < 0).mean():>4.0%} {(d < -.05).mean():>4.0%} {d.mean() * 100:+5.2f}" if len(d) else "-"
for m in list(range(1, 13)) + [0]:
    row = []
    for below in (False, True):
        for a, b in (IS, OOS):
            d = G.loc[a:b]
            d = d[(d.below == below) & ((d.nmonth == m) | (m == 0))].nxt
            row.append(cell(d))
    say(f"{MN[m - 1] if m else 'ALL':>5} " + " ".join(f"{c:>22}" for c in row))
say("cell = n, P(down), P(<-5%), mean %. Question: is Sep-below worse than ALL-below (else it is just the trend filter)?")

block("2. Rank of each month among below-MA months, both halves (is Sep an outlier or noise?)")
for a, b, tag in ((*IS, "IS"), (*OOS, "OOS")):
    d = G.loc[a:b]
    d = d[d.below].groupby("nmonth").nxt.agg(["count", lambda x: (x < 0).mean(), "mean"])
    d.columns = ["n", "down", "mean"]
    d = d.sort_values("down", ascending=False)
    say(f"{tag}: " + "  ".join(f"{MN[m - 1]} {r.down:.0%}({int(r.n)})" for m, r in d.iterrows()))

block("3. Strategies with T-bill cash (skip = hold T-bills that month)")


def run(df, skip, tag):
    r = np.where(skip, df.cash, df.nxt)
    eq = np.cumprod(1 + r)
    yrs = len(r) / 12
    dd = (eq / np.maximum(np.maximum.accumulate(eq), 1) - 1).min()   # base 1 counts a first-month loss
    # worst 12 months held: shows the tail, not only the mean
    worst = pd.Series(r).nsmallest(5).mean() * 100
    say(f"{tag:<34} CAGR={eq[-1] ** (1 / yrs) - 1:+.2%} maxDD={dd:.1%} inMkt={1 - np.mean(skip):.0%} "
        f"worst5 avg={worst:+.1f}% skipped-month mean={df.nxt[skip].mean() * 100 if skip.any() else 0:+.2f}%")


for name, df in (("^GSPC price IS 1960-89", G.loc["1960":"1989"]), ("^GSPC price OOS 1990+", G.loc["1990":]),
                 ("SPY TR 1993+", S)):
    say(f"-- {name}")
    sep, below = (df.nmonth == 9).values, df.below.values
    run(df, np.zeros(len(df), bool), "buy&hold")
    run(df, sep, "skip Sep")
    run(df, sep & below, "skip Sep only if below 10m MA")
    run(df, below, "skip every month below 10m MA")
    run(df, below & np.isin(df.nmonth, [5, 6, 7, 8, 9, 10]), "skip May-Oct if below MA")
    run(df, sep | below, "skip Sep, and below MA")
    # round 4: month sets picked from the IS ranking in section 2 (top 3 / bottom 3 below-MA months), judged OOS
    bad3 = below & np.isin(df.nmonth, [2, 6, 9])
    run(df, bad3, "skip Feb/Jun/Sep if below MA")
    run(df, below & ~np.isin(df.nmonth, [4, 10, 11]), "below MA, but hold Apr/Oct/Nov")
    by = pd.DataFrame({"bh": df.nxt.values, "rule": np.where(bad3, df.cash, df.nxt)}, index=df.index)
    by = (1 + by).groupby(by.index.year // 10 * 10).prod() - 1
    say("   Feb/Jun/Sep-below rule minus buy&hold by decade, pts: " + "  ".join(f"{d}s {(r.rule - r.bh) * 100:+.1f}" for d, r in by.iterrows()))

_tmp = str(OUT) + ".tmp"
open(_tmp, "w").write("```text\n" + "\n".join(lines) + "\n```\n")
os.replace(_tmp, OUT)
print("wrote", OUT)
