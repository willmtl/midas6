"""Can the calendar month or the recent run of months predict a down month for the S&P 500 / SPY?
Monthly closes of ^GSPC (price, 1928+) and SPY (total return, 1993+) from yfinance. Month classes: up > +T, down < -T,
neutral otherwise (T = 1% unless swept). Every table reports P(down), P(<-5%) tail, mean and quantiles of next month,
split in-sample 1950-1989 / out-of-sample 1990+ (rules picked IS must hold OOS), plus SPY 1993+ as a check.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/month_seasonality.py"""
import os
import math
import numpy as np
import pandas as pd
import yfinance as yf

OUT = "engine/reports/month_seasonality.md"
lines = []


def say(s=""):
    print(s)
    lines.append(str(s))


def monthly(tk, start):
    px = yf.download(tk, start=start, auto_adjust=True, progress=False)["Close"].squeeze()
    m = px.resample("ME").last()
    r = m.pct_change().dropna()
    return r[r.index < pd.Timestamp.today().normalize().replace(day=1)]   # drop the unfinished month


def binom_p(k, n, p):   # two-sided exact binomial test
    lg = lambda i: math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log(1 - p)
    pk = [math.exp(lg(i)) for i in range(n + 1)]
    return min(1.0, sum(x for x in pk if x <= pk[k] * (1 + 1e-9)))


def stats(nxt, base_down):
    n = len(nxt)
    if n == 0:
        return dict(n=0)
    d = int((nxt < 0).sum())
    return dict(n=n, down=d / n, tail5=(nxt < -0.05).mean(), mean=nxt.mean() * 100, med=nxt.median() * 100,
                q10=nxt.quantile(.1) * 100, q90=nxt.quantile(.9) * 100, p=binom_p(d, n, base_down))


def fmt(tag, s):
    if s["n"] == 0:
        return f"{tag:<28} n=0"
    return (f"{tag:<28} n={s['n']:>4} Pdown={s['down']:.0%} P<-5%={s['tail5']:.0%} mean={s['mean']:+.2f} "
            f"med={s['med']:+.2f} q10={s['q10']:+.1f} q90={s['q90']:+.1f} p={s['p']:.3f}")


def classify(r, t):
    return np.where(r > t, "U", np.where(r < -t, "D", "N"))


def runlen(c):   # length of the current same-class run ending at each month
    out, k = [], 0
    for i, x in enumerate(c):
        k = k + 1 if i and x == c[i - 1] else 1
        out.append(k)
    return np.array(out)


def frame(r, t=0.01):
    df = pd.DataFrame({"r": r})
    df["cls"] = classify(df.r.values, t)
    df["run"] = runlen(df.cls.values)
    df["nxt"] = df.r.shift(-1)
    df["nmonth"] = (df.index + pd.offsets.MonthEnd(1)).month
    for k in (3, 6, 12):
        df[f"cum{k}"] = (1 + df.r).rolling(k).apply(np.prod, raw=True) - 1
    df["ups12"] = (df.r > 0).rolling(12).sum()
    df["vol6"] = df.r.rolling(6).std()
    return df.dropna(subset=["nxt"])


PERIODS = {"IS 1950-89": ("1950", "1989"), "OOS 1990+": ("1990", "2100"), "ALL 1928+": ("1900", "2100")}


def split(df, name):
    a, b = PERIODS[name]
    return df[(df.index.year >= int(a)) & (df.index.year <= int(b))]


def section(title):
    say()
    say("=" * 110)
    say(title)
    say("=" * 110)


if __name__ == "__main__":
    gspc, spy = monthly("^GSPC", "1927-12-01"), monthly("SPY", "1993-01-01")
    say(f"^GSPC months {gspc.index[0]:%Y-%m}..{gspc.index[-1]:%Y-%m} n={len(gspc)}; SPY TR {spy.index[0]:%Y-%m}..{spy.index[-1]:%Y-%m} n={len(spy)}")
    G, S = frame(gspc), frame(spy)
    sets = {k: split(G, k) for k in PERIODS} | {"SPY 1993+": S}

    section("1. Base rates (next month)")
    for k, df in sets.items():
        say(fmt(k, stats(df.nxt, 0.5)) + f"  [base Pdown used for p-values below]")
    base = {k: (df.nxt < 0).mean() for k, df in sets.items()}

    section("2. Calendar month: which month is down most often?")
    for k, df in sets.items():
        say(f"-- {k}")
        for m in range(1, 13):
            say(fmt(pd.Timestamp(2000, m, 1).strftime("%b"), stats(df.nxt[df.nmonth == m], base[k])))

    section("3. Streaks: after N consecutive up / neutral / down months (T=1%), next month")
    for k, df in sets.items():
        say(f"-- {k}")
        for c, nm in (("U", "up"), ("N", "neutral"), ("D", "down")):
            for n in range(1, 7):
                sel = (df.cls == c) & (df.run >= n)
                say(fmt(f"{n}+ {nm} in a row", stats(df.nxt[sel], base[k])))

    section("3b. Threshold sweep: '3+ up in a row' and '3+ neutral in a row' for T = 0 / 0.5% / 1% / 2%")
    for t in (0.0, 0.005, 0.01, 0.02):
        for k in ("IS 1950-89", "OOS 1990+"):
            df = split(frame(gspc, t), k)
            b = (df.nxt < 0).mean()
            for c, nm in (("U", "up"), ("N", "neutral")):
                say(fmt(f"T={t:.1%} {k[:3]} 3+{nm}", stats(df.nxt[(df.cls == c) & (df.run >= 3)], b)))

    section("4. Last 3 months pattern (U/N/D, T=1%) -> next month, patterns with n>=15 ALL")
    for k, df in sets.items():
        pat = df.cls.shift(2) + df.cls.shift(1) + df.cls
        say(f"-- {k}")
        for p_ in sorted(pat.dropna().unique()):
            s = stats(df.nxt[pat == p_], base[k])
            if s["n"] >= 15 or k == "SPY 1993+" and s["n"] >= 8:
                say(fmt(p_, s))

    section("5. Momentum / mean-reversion: next month by quintile of trailing 3/6/12-month return and #up months in 12")
    for k, df in sets.items():
        say(f"-- {k}")
        for col in ("cum3", "cum6", "cum12", "ups12", "vol6"):
            d = df.dropna(subset=[col])
            q = pd.qcut(d[col].rank(method="first"), 5, labels=False)
            for i in range(5):
                say(fmt(f"{col} Q{i + 1} ({d[col][q == i].min():+.2f}..{d[col][q == i].max():+.2f})", stats(d.nxt[q == i], base[k])))

    section("6. Streak x calendar month: 3+ up months in a row, by the month that follows")
    for k, df in sets.items():
        say(f"-- {k}")
        for m in range(1, 13):
            sel = (df.cls == "U") & (df.run >= 3) & (df.nmonth == m)
            say(fmt(pd.Timestamp(2000, m, 1).strftime("%b") + " after 3+U", stats(df.nxt[sel], base[k])))

    section("7. Presidential cycle (year 1 = post-election) x half-year (Nov-Apr vs May-Oct)")
    for k, df in sets.items():
        say(f"-- {k}")
        yr = (df.index + pd.offsets.MonthEnd(1)).year
        cyc = (yr - 1953) % 4 + 1
        win = df.nmonth.isin([11, 12, 1, 2, 3, 4])
        for c in range(1, 5):
            for w, nm in ((True, "Nov-Apr"), (False, "May-Oct")):
                say(fmt(f"cycle yr{c} {nm}", stats(df.nxt[(cyc == c) & (win == w)], base[k])))

    section("8. January barometer: Jan return sign -> Feb-Dec months")
    for k, df in sets.items():
        yr = (df.index + pd.offsets.MonthEnd(1)).year
        jan = df.r[df.index.month == 1]
        jan.index = jan.index.year
        jr = pd.Series(yr, index=df.index).map(jan)
        janup, jandn = jr > 0, jr <= 0             # a year with no January return (SPY 1993) is neither, not "Jan down"
        rest = df.nmonth >= 2
        say(fmt(f"{k} Jan up -> Feb-Dec", stats(df.nxt[rest & janup], base[k])))
        say(fmt(f"{k} Jan dn -> Feb-Dec", stats(df.nxt[rest & jandn], base[k])))

    section("9. Rule search: every (calendar month x streak class x N) rule, picked IS (n>=10, Pdown>=60%), checked OOS")
    isd, oos = split(G, "IS 1950-89"), split(G, "OOS 1990+")
    hits = []
    for m in [None] + list(range(1, 13)):
        for c in ("U", "N", "D", None):
            for n in (1, 2, 3, 4):
                if c is None and n > 1:
                    continue
                def sel(df):
                    s = pd.Series(True, index=df.index)
                    if m: s &= df.nmonth == m
                    if c: s &= (df.cls == c) & (df.run >= n)
                    return s
                a, b = stats(isd.nxt[sel(isd)], base["IS 1950-89"]), stats(oos.nxt[sel(oos)], base["OOS 1990+"])
                if a["n"] >= 10 and a["down"] >= 0.6:
                    hits.append((f"m={m} cls={c} N={n}", a, b))
    say(f"{len(hits)} rules pass IS out of ~{13 * 13} tried (expect ~{13 * 13 * 0.05:.0f} by chance at 5%)")
    for tag, a, b in sorted(hits, key=lambda h: -h[1]["down"]):
        say(fmt("IS  " + tag, a))
        say(fmt("OOS " + tag, b))

    section("10. Trading test: hold SPY, sit in cash (0%) in months a rule flags as likely down")
    def perf(r):
        eq = (1 + r).cumprod()
        yrs = len(r) / 12
        return f"CAGR={eq.iloc[-1] ** (1 / yrs) - 1:+.2%} maxDD={(eq / eq.cummax().clip(lower=1) - 1).min():.1%} inMkt={(r != 0).mean():.0%}"
    rules = {"buy&hold": lambda df: pd.Series(False, index=df.index),
             "skip Sep": lambda df: df.nmonth == 9,
             "skip May-Oct": lambda df: df.nmonth.between(5, 10),
             "skip after 3+ up": lambda df: (df.cls == "U") & (df.run >= 3),
             "skip after 3+ neutral": lambda df: (df.cls == "N") & (df.run >= 3),
             "skip when cum12<0": lambda df: df.cum12 < 0}
    for k, df in sets.items():
        say(f"-- {k}")
        for nm, f in rules.items():
            flag = f(df).fillna(False)
            say(f"{nm:<24} {perf(df.nxt.where(~flag, 0.0))}")

    _tmp = str(OUT) + ".tmp"
    open(_tmp, "w").write("```text\n" + "\n".join(lines) + "\n```\n")
    os.replace(_tmp, OUT)
    print("wrote", OUT)
