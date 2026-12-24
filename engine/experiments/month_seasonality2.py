"""Seasonality round 2 (after month_seasonality.py): isolate the bad Septembers, presidential cycle x calendar month,
decennial cycle, turn-of-month and day-of-month (daily ^GSPC 1950+), a naive-Bayes down-month score built IS and
scored OOS (AUC, hit rate in the top score decile), and combined skip-to-cash strategies. IS 1950-89 / OOS 1990+.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/month_seasonality2.py"""
import os
import numpy as np
import pandas as pd
import yfinance as yf
from engine.experiments.month_seasonality import say, lines, stats, fmt, frame, PERIODS

OUT = "engine/reports/month_seasonality2.md"
IS, OOS = PERIODS["IS 1950-89"], PERIODS["OOS 1990+"]

px = yf.download("^GSPC", start="1927-01-01", auto_adjust=True, progress=False)["Close"].squeeze()
m = px[px.index < px.index[-1].to_period("M").to_timestamp()].resample("ME").last().pct_change().dropna()   # drop the (possibly partial) last month
m = m[m.index < pd.Timestamp.now("America/New_York").normalize().tz_localize(None).replace(day=1)]
df = frame(m)
df["ny"] = (df.index + pd.offsets.MonthEnd(1)).year                # year of the month being predicted
df["cyc"] = (df.ny - 1) % 4 + 1                                      # 1 = post-election (1929, 1953, ... 2025)
df["dec"] = df.ny % 10
df["prev"] = df.r                                                    # the month just closed
df["above10"] = (px.resample("ME").last() > px.resample("ME").last().rolling(10).mean()).reindex(df.index)
base = {k: (df.loc[a:b].nxt < 0).mean() for k, (a, b) in PERIODS.items()}


def block(title):
    say(); say("=" * 110); say(title); say("=" * 110)


def show(tag, mask, periods=PERIODS):
    for k, (a, b) in periods.items():
        s = df.loc[a:b][mask.loc[a:b]].nxt
        say(fmt(f"{k[:3]} {tag}", stats(s, base[k])))


block("1. Septembers: which ones are bad? (feature known at the end of August)")
sep = df.nmonth == 9
show("Sep all", sep)
show("Sep, Aug up", sep & (df.prev > 0))
show("Sep, Aug down", sep & (df.prev < 0))
show("Sep, cum12<0", sep & (df.cum12 < 0))
show("Sep, cum12>=0", sep & (df.cum12 >= 0))
show("Sep, below 10m MA", sep & ~df.above10.astype(bool))
show("Sep, above 10m MA", sep & df.above10.astype(bool))
show("Sep, midterm yr2", sep & (df.cyc == 2))
show("Sep, not yr2", sep & (df.cyc != 2))
show("Sep, cum6 > 10%", sep & (df.cum6 > 0.10))
say("Worst 12 Septembers since 1928 (return, cum12 before, cycle yr, Aug):")
for d, row in df[sep].nsmallest(12, "nxt").iterrows():
    say(f"  {row.ny} Sep {row.nxt:+.1%}  cum12={row.cum12:+.0%}  yr{row.cyc}  Aug={row.prev:+.1%}  above10={bool(row.above10)}")

block("2. Presidential cycle x calendar month: P(down) IS | OOS, cells where both halves agree flagged")
say(f"{'':6}" + "".join(f"{mn:>14}" for mn in ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]))
agree = []
for c in range(1, 5):
    row = f"yr{c}  "
    for mn in range(1, 13):
        cell = (df.cyc == c) & (df.nmonth == mn)
        a, b = df.loc[IS[0]:IS[1]][cell].nxt, df.loc[OOS[0]:OOS[1]][cell].nxt
        pa, pb = (a < 0).mean(), (b < 0).mean()
        row += f"   {pa:4.0%}|{pb:4.0%}{'*' if min(pa, pb) >= .6 else ('+' if max(pa, pb) <= .2 else ' ')}"
        if min(pa, pb) >= .6 or max(pa, pb) <= .2:
            agree.append((c, mn, len(a), pa, a.mean(), len(b), pb, b.mean()))
    say(row)
say("* = down >=60% in both halves, + = down <=20% in both halves (each cell n~10 IS, ~9 OOS; 48 cells, so ~2-3")
say("    cells per side pass by chance)")
for c, mn, na, pa, ma, nb, pb, mb in agree:
    say(f"  yr{c} m{mn:>2}: IS n={na} down={pa:.0%} mean={ma:+.2%} | OOS n={nb} down={pb:.0%} mean={mb:+.2%}")

block("3. Midterm year (yr2) May-Oct vs the rest, and yr3 Nov-Apr (round 1 leads)")
mid = (df.cyc == 2) & df.nmonth.between(5, 10)
show("yr2 May-Oct", mid)
show("yr2 May-Oct cum12<0", mid & (df.cum12 < 0))
show("yr2 May-Oct cum12>=0", mid & (df.cum12 >= 0))
pre = ((df.cyc == 2) & (df.nmonth >= 11)) | ((df.cyc == 3) & (df.nmonth <= 4))   # Nov of midterm -> Apr of yr3
show("yr2 Nov - yr3 Apr", pre)
show("everything else", ~mid & ~pre)

block("4. Decennial cycle: P(down) by last digit of the year")
for dd in range(10):
    show(f"year ends {dd}", df.dec == dd)

block("5. Daily: turn-of-month (last day + first 3 days) vs rest, and by trading day of month (^GSPC 1950+)")
d = px.loc["1950":].pct_change().dropna()
dd = pd.DataFrame({"r": d})
dd["ym"] = dd.index.to_period("M")
dd["tdm"] = dd.groupby("ym").cumcount() + 1
dd["tdm_back"] = dd.groupby("ym").cumcount(ascending=False) + 1
dd["tom"] = (dd.tdm <= 3) | (dd.tdm_back == 1)
for k, (a, b) in {"IS 1950-89": IS, "OOS 1990+": OOS}.items():
    x = dd.loc[a:b]
    for lab, msk in (("turn-of-month 4d", x.tom), ("other days", ~x.tom)):
        s = x[msk].r
        say(f"{k} {lab:<18} n={len(s):>5} Pdown={(s < 0).mean():.1%} mean={s.mean()*1e4:+.1f}bp "
            f"q05={s.quantile(.05)*100:+.2f}% q95={s.quantile(.95)*100:+.2f}% share of total log return="
            f"{np.log1p(s).sum() / np.log1p(x.r).sum():.0%}")
say("Mean bp by trading day of month (1..5, then counting back -5..-1 from month end), IS | OOS:")
for lab, col, rng in (("day", "tdm", range(1, 8)), ("back", "tdm_back", range(7, 0, -1))):
    for i in rng:
        a, b = dd.loc[IS[0]:IS[1]], dd.loc[OOS[0]:OOS[1]]
        say(f"  {lab} {i:>2}: {a[a[col] == i].r.mean()*1e4:+5.1f} | {b[b[col] == i].r.mean()*1e4:+5.1f}  "
            f"Pdown {(a[a[col] == i].r < 0).mean():.0%} | {(b[b[col] == i].r < 0).mean():.0%}")

block("6. Naive-Bayes down-month score: features fitted IS 1950-89, scored OOS 1990+")
feats = {"nmonth": df.nmonth, "cyc": df.cyc, "half": df.nmonth.between(5, 10), "prevcls": df.cls,
         "cum12neg": df.cum12 < 0, "above10": df.above10.astype(bool), "vol6q": pd.cut(df.vol6, [-np.inf, *df.vol6.loc["1950":"1989"].quantile([1 / 3, 2 / 3]), np.inf], labels=False)}   # IS terciles
y = df.nxt < 0
tr, te = df.index <= pd.Timestamp("1989-12-31"), df.index >= pd.Timestamp("1950-01-01")
tr = tr & te
te = df.index >= pd.Timestamp("1990-01-01")
prior = np.log(y[tr].mean() / (1 - y[tr].mean()))


def lo(f):   # per-feature log-likelihood ratio with Laplace smoothing
    t = pd.crosstab(f[tr], y[tr]) + 1
    return np.log((t[True] / t[True].sum()) / (t[False] / t[False].sum()))


def auc(score, lab):
    r = score.rank()
    p, n = lab.sum(), (~lab).sum()
    return (r[lab].sum() - p * (p + 1) / 2) / (p * n)


tables = {k: lo(f) for k, f in feats.items()}
for k, t in tables.items():
    sc = feats[k].map(t).fillna(0)
    say(f"  single feature {k:<9} AUC IS={auc(sc[tr], y[tr]):.3f} OOS={auc(sc[te], y[te]):.3f}")
score = prior + sum(feats[k].map(t).fillna(0) for k, t in tables.items())
cal = [k for k in ("nmonth", "cyc", "half")]
score_cal = prior + sum(feats[k].map(tables[k]).fillna(0) for k in cal)
for lab, sc in (("all features", score), ("calendar only (month, cycle, half)", score_cal)):
    say(f"  {lab:<36} AUC IS={auc(sc[tr], y[tr]):.3f} OOS={auc(sc[te], y[te]):.3f}  (0.5 = coin flip)")
    q = pd.qcut(sc[te], 10, labels=False, duplicates="drop")
    top, bot = df[te][q == q.max()].nxt, df[te][q == q.min()].nxt
    say(fmt("    OOS top decile (most bearish)", stats(top, base["OOS 1990+"])))
    say(fmt("    OOS bottom decile (most bullish)", stats(bot, base["OOS 1990+"])))

block("7. Strategies: hold ^GSPC (price), cash 0% when the rule says skip; IS / OOS / ALL")
rules = {
    "buy&hold": pd.Series(False, df.index),
    "skip Sep": df.nmonth == 9,
    "skip Sep if Aug up": (df.nmonth == 9) & (df.prev > 0),
    "skip yr2 May-Oct": mid,
    "skip Sep + yr2 May-Oct": (df.nmonth == 9) | mid,
    "skip below 10m MA": ~df.above10.astype(bool),
    "skip Sep or below 10m MA": (df.nmonth == 9) | ~df.above10.astype(bool),
    "skip May-Oct only if below MA": df.nmonth.between(5, 10) & ~df.above10.astype(bool),
    "skip NB score top 20% (IS cut)": score > score[tr].quantile(.8),
}
for k, (a, b) in PERIODS.items():
    say(f"-- {k}")
    for name, skip in rules.items():
        x = df.loc[a:b]
        r = np.where(skip.loc[a:b], 0.0, x.nxt)
        eq = np.cumprod(1 + r)
        yrs = len(r) / 12
        dd_ = (eq / np.maximum(np.maximum.accumulate(eq), 1) - 1).min()   # base 1 counts a first-month loss
        missed = x.nxt[skip.loc[a:b]]
        say(f"{name:<32} CAGR={eq[-1] ** (1 / yrs) - 1:+.2%} maxDD={dd_:+.1%} inMkt={1 - skip.loc[a:b].mean():.0%} "
            f"skipped mean={missed.mean() * 100 if len(missed) else 0:+.2f}% skipped P<-5%={(missed < -.05).mean() if len(missed) else 0:.0%}")

_tmp = str(OUT) + ".tmp"
open(_tmp, "w").write("```text\n" + "\n".join(lines) + "\n```\n")
os.replace(_tmp, OUT)
print("wrote", OUT)
