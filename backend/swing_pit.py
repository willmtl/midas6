"""Survivorship / membership check for swing_scanner.py's stock BUY rules: universe = top 100 US names by the prior year's
average dollar volume among companies with $5B+ revenue reported that year (revenue screens out reverse-split
penny stocks whose adjusted price x raw volume looks huge; DB candles, delisted names included), signals 2017+, vs the fixed ST list over the same years.
Next open, +20% target, no stop, 21 sessions."""
import os
import yfinance as yf, numpy as np, pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
from exits import bracket, days
from swing_portfolio import research, sim, trend
from swing_scanner import ST, scan, pit_top

top = pit_top(int(os.environ.get("PIT_N", 100)))   # PIT_N=200: a wider list
names = sorted(set().union(*top.values()) | {t.replace("-", ".") for t in ST} | {"SPY"})
C = pd.DataFrame(list(__import__("core.models", fromlist=["Candle"]).Candle.objects.filter(ticker__in=names, interval="1d")
                      .values_list("ticker", "date", "open", "high", "low", "close")), columns=["t", "d", "o", "h", "l", "c"])
out, tr, S = [], [], []
spy = C[C.t == "SPY"].set_index(pd.to_datetime(C[C.t == "SPY"].d)).c.astype(float).sort_index().loc["2017":]
for t, b in C[C.t != "SPY"].groupby("t"):
    b = b.sort_values("d").set_index(pd.to_datetime(b.d.sort_values()).values).astype({k: float for k in "ohlc"})
    c0 = b.c
    if b.index[-1] < spy.index[-1] - pd.Timedelta(days=10):   # delisted: hold through the window at its last traded price
        b = pd.concat([b, pd.DataFrame({k: b.c.iloc[-1] for k in "ohlc"}, index=spy.index[spy.index > b.index[-1]][:63])])
    o, h, l, c = b.o.values, b.h.values, b.l.values, b.c.values
    for d, _, k, dd, rr, ret in scan(t, c0, len(c0),float(os.environ.get("DAY", .04)), float(os.environ.get("DAY30", 0)), int(os.environ.get("L35", 35)), int(os.environ.get("L30", 30)), int(os.environ.get("A", 5)), int(os.environ.get("B", 30)), int(os.environ.get("W", 10))):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= 2017 and i >= 252 and i + 43 <= len(b) and i + 1 < len(c0):   # entry on a real bar
            S.append((t in top.get(d.year, ()), k, t, b.index, o, h, l, c, i, dd, rr, ret))
        if d.year >= 2017 and i >= 252 and i + 22 <= len(b) and i + 1 < len(c0):
            out.append((k, t, d.year, t in top.get(d.year, ()), t.replace(".", "-") in ST, 100 * bracket(o, h, l, c, i, 21, .2, -9)))
            n = days(o, h, l, i, 21, .2, -9)
            tr.append((out[-1][3], out[-1][4], (b.index[i + 1], b.index[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, out[-1][5] / 100,
                                                pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1]))))
X = int(os.environ.get("H", 21)), float(os.environ.get("TP", .2)), float(os.environ.get("SL", -9))   # exit knobs
F = compile(os.environ.get("FILT", "True"), "FILT", "eval")   # research entry filter on o/h/l/c/i/dd/ret/k
if os.environ.get("GRID"):   # quick: only the playbook portfolio (no RSI<25, +20 / 21d, idle in SPY above its 200d)
    S0 = C[C.t == "SPY"].set_index(pd.to_datetime(C[C.t == "SPY"].d)).c.astype(float).sort_index()
    tp = (1 + S0.pct_change().fillna(0) * trend(S0, "sma200").shift().fillna(False)).cumprod().loc["2017":]
    q = [(ix[i + 1], ix[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, bracket(o, h, l, c, i, *X), pd.Series(c[i + 1:i + n + 1] / o[i + 1], ix[i + 1:i + n + 1]))
         for pit, k, t, ix, o, h, l, c, i, dd, rr, ret in S if pit and ("25" not in k or os.environ.get("ALL25")) and eval(F, dict(o=o, h=h, l=l, c=c, i=i, dd=dd, ret=ret, k=k))
         for n in [days(o, h, l, i, *X)]]
    q, s, w = research(q, S0)   # full history: the 200d average must exist from 2017's first day
    if os.environ.get("EQ"):   # research: save the N=10 book's daily equity for blending
        _dst = os.environ["EQ"]
        _tmp = str(_dst) + ".tmp"
        sim(q, 10, .002, spy[s:], tp[s:], True, w=w)[3].rename("cb").to_csv(_tmp)
        os.replace(_tmp, _dst)
    print(f"GRID n {len(q)} mean {100 * np.mean([x[4] for x in q]):4.1f}%  " + "  ".join(f"N={N:<2} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (7, 10) for r in [sim(q, N, .002, spy[s:], tp[s:], True, w=w)]))
    raise SystemExit
o = pd.DataFrame(out, columns=["rule", "t", "year", "pit", "st", "r"])
agg = dict(n=("r", "size"), mean=("r", "mean"), median=("r", "median"), win=("r", lambda x: 100 * (x > 0).mean()), worst=("r", "min"))
pd.set_option("display.width", 200)
for lab, m in (("fixed ST list", o.st), ("PIT top-100 dollar volume", o.pit), ("PIT, not in ST", o.pit & ~o.st)):
    print(f"\n{lab}\n" + o[m].groupby("rule").agg(**agg).round(1).to_string())
print("\nPIT names not in ST:", ", ".join(sorted(set(o[o.pit & ~o.st].t))))

print(f"\nportfolio 2017+, ranked, cost 0.2% (CAGR / max DD, daily mark-to-market); SPY {100 * ((spy.iloc[-1] / spy.iloc[0]) ** (365.25 / (spy.index[-1] - spy.index[0]).days) - 1):.1f}% / {100 * (spy / spy.cummax() - 1).min():.0f}%")
for lab, j, f in (("fixed ST list", 1, lambda q: 1), ("PIT universe", 0, lambda q: 1), ("PIT, no RSI<25", 0, lambda q: q[2] > -2)):
    for N in (3, 5, 10):
        r = [sim([q for *m, q in tr if m[j] and f(q)], N, .002, spy, pk, True) for pk in (False, True)]
        print(f"{lab:<14} N={N:<2} trades {r[0][0]:>4}   cash idle {r[0][1]:5.1f}% {r[0][2]:4.0f}%   idle in SPY {r[1][1]:5.1f}% {r[1][2]:4.0f}%")

print("\nPIT exits (signals with 42 sessions of data): per trade mean / win / worst; portfolio N=10 ranked, idle in SPY")
for tp, sl, H in ((.2, -9, 21), (9, -9, 21), (.2, -.3, 21), (.2, -9, 42), (.3, -9, 42), (9, -9, 42), (.3, -.3, 42)):
    for no25 in (False, True):
        q = [(ix[i + 1], ix[i + days(o, h, l, i, H, tp, sl)], ("25" in k) * -2 + ("30 +" in k) * -1, t, bracket(o, h, l, c, i, H, tp, sl),
              pd.Series(c[i + 1:i + days(o, h, l, i, H, tp, sl) + 1] / o[i + 1], ix[i + 1:i + days(o, h, l, i, H, tp, sl) + 1]))
             for pit, k, t, ix, o, h, l, c, i, *_ in S if pit and not (no25 and "25" in k)]
        r = np.array([x[4] for x in q]) * 100
        _, cg, md, _ = sim(q, 10, .002, spy, True, True)
        print(f"tp {tp:<3} sl {sl:<4} H {H}  {'no RSI<25' if no25 else 'all rules':<9}  n {len(r):>3}  {r.mean():5.1f}% {(r > 0).mean():4.0%} {r.min():5.0f}%   portfolio {cg:5.1f}% {md:4.0f}%")

print("\nPIT sizing / ranking (+20, no stop, 21d, idle in SPY, 0.2% cost): CAGR / max DD")
R = {"rule": lambda k, dd, rr, ret: ("25" in k) * -2 + ("30 +" in k) * -1, "deepest drop": lambda k, dd, rr, ret: dd,
     "shallowest drop": lambda k, dd, rr, ret: -dd, "lowest RSI": lambda k, dd, rr, ret: rr, "biggest day": lambda k, dd, rr, ret: -ret,
     "no rank (A-Z)": lambda k, dd, rr, ret: 0}
for no25 in (False, True):
    for lab, f in R.items():
        q = [(ix[i + 1], ix[i + days(o, h, l, i, 21, .2, -9)], f(k, dd, rr, ret), t, bracket(o, h, l, c, i, 21, .2, -9),
              pd.Series(c[i + 1:i + days(o, h, l, i, 21, .2, -9) + 1] / o[i + 1], ix[i + 1:i + days(o, h, l, i, 21, .2, -9) + 1]))
             for pit, k, t, ix, o, h, l, c, i, dd, rr, ret in S if pit and not (no25 and "25" in k)]
        print(f"{'no RSI<25' if no25 else 'all rules':<9} {lab:<15} " + "  ".join(f"N={N:<2} {sim(q, N, .002, spy, True, True)[1]:5.1f}% {sim(q, N, .002, spy, True, True)[2]:4.0f}%" for N in (5, 7, 10, 15, 20)))

print("\nPIT RSI<25 with its own stop (others +20, no stop, 21d; ranked, idle in SPY)")
for sl in (-.2, -.3, -.4):
    q = [(ix[i + 1], ix[i + days(o, h, l, i, 21, .2, z)], ("25" in k) * -2 + ("30 +" in k) * -1, t, bracket(o, h, l, c, i, 21, .2, z),
          pd.Series(c[i + 1:i + days(o, h, l, i, 21, .2, z) + 1] / o[i + 1], ix[i + 1:i + days(o, h, l, i, 21, .2, z) + 1]))
         for pit, k, t, ix, o, h, l, c, i, *_ in S if pit for z in [sl if "25" in k else -9]]
    print(f"stop {sl:.0%}  " + "  ".join(f"N={N:<2} {sim(q, N, .002, spy, True, True)[1]:5.1f}% {sim(q, N, .002, spy, True, True)[2]:4.0f}%" for N in (7, 10)))

print("\nPIT no RSI<25: vol-scaled size / sector cap (ranked by rule, idle in SPY)")
q = [(ix[i + 1], ix[i + days(o, h, l, i, 21, .2, -9)], ("30 +" in k) * -1, t, bracket(o, h, l, c, i, 21, .2, -9),
      pd.Series(c[i + 1:i + days(o, h, l, i, 21, .2, -9) + 1] / o[i + 1], ix[i + 1:i + days(o, h, l, i, 21, .2, -9) + 1]))
     for pit, k, t, ix, o, h, l, c, i, *_ in S if pit and "25" not in k]
v = {(t, ix[i + 1]): np.std(np.diff(np.log(c[i - 20:i + 1]))) for pit, k, t, ix, o, h, l, c, i, *_ in S if pit and "25" not in k}
m = np.median(list(v.values()))
sec = {}
for t in {x[3] for x in q}:   # yfinance sector (today's): delisted names get none and no cap
    try:
        sec[t] = yf.Ticker(t).info["sector"]
    except Exception:
        pass
print(f"sector known for {sum(x[3] in sec for x in q)}/{len(q)} trades")
for lab, kw in [("equal", {}), ("vol-scaled 0.5-2x", dict(w={x: np.clip(m / s, .5, 2) for x, s in v.items()})),
                ("vol-scaled 0.5-1x", dict(w={x: np.clip(m / s, .5, 1) for x, s in v.items()})),
                ("sector cap 2", dict(sec=sec, cap=2)), ("sector cap 3", dict(sec=sec, cap=3))]:
    print(f"{lab:<18} " + "  ".join(f"N={N:<2} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (5, 7, 10) for r in [sim(q, N, .002, spy, True, True, **kw)]))


def trail(o, h, l, c, i, H, a, g):
    """sessions held, return: once a high is +a over entry, sell when the low gives back g from the highest high (open if gapped through), else close day H"""
    e, pk = o[i + 1], 0.
    for j in range(i + 1, i + H + 1):
        if pk >= e * (1 + a) and l[j] <= pk * (1 - g):
            return j - i, min(o[j], pk * (1 - g)) / e - 1
        pk = max(pk, h[j])
    return H, c[i + H] / e - 1


def port(f):
    """no RSI<25, ranked by rule; f(k, o, h, l, c, i) -> (sessions, return)"""
    q = [(ix[i + 1], ix[i + n], ("30 +" in k) * -1, t, r, pd.Series(c[i + 1:i + n + 1] / o[i + 1], ix[i + 1:i + n + 1]))
         for pit, k, t, ix, o, h, l, c, i, *_ in S if pit and "25" not in k for n, r in [f(k, o, h, l, c, i)]]
    return f"mean {100 * np.mean([x[4] for x in q]):4.1f}%  " + "  ".join(f"N={N:<2} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (7, 10) for r in [sim(q, N, .002, spy, True, True)])


print("\nPIT exits, no RSI<25 (idle in SPY): trade mean, CAGR / max DD")
fx = lambda tp, H=21: lambda k, o, h, l, c, i: (days(o, h, l, i, H, tp, -9), bracket(o, h, l, c, i, H, tp, -9))
print(f"{'+20 fixed':<26}", port(fx(.2)))
for tp35, tp30 in [(.1, .2), (.15, .2), (.15, .3), (.2, .3), (.1, .3)]:
    print(f"{f'< 35 +{tp35:.0%}, < 30 +{tp30:.0%}':<26}", port(lambda k, o, h, l, c, i: fx(tp35 if "35" in k else tp30)(k, o, h, l, c, i)))
for a, g, H in [(.1, .05, 21), (.1, .1, 21), (.15, .07, 21), (.2, .1, 30), (.1, .07, 42), (.15, .1, 42)]:
    print(f"{f'trail +{a:.0%} give {g:.0%} {H}d':<26}", port(lambda k, o, h, l, c, i: trail(o, h, l, c, i, H, a, g)))

print("\nPIT entry filters, no RSI<25, +20 / no stop / 21d (idle in SPY): n, trade mean, CAGR / max DD")
S0 = C[C.t == "SPY"].set_index(pd.to_datetime(C[C.t == "SPY"].d)).c.astype(float).sort_index()
up200 = (S0 > S0.rolling(200).mean()).loc["2017":]
F = {"all": lambda k, t, ix, o, c, i: True,
     "SPY above 200d": lambda k, t, ix, o, c, i: up200.asof(ix[i]),
     "SPY below 200d": lambda k, t, ix, o, c, i: not up200.asof(ix[i]),
     "next open not gapping up 2%+": lambda k, t, ix, o, c, i: o[i + 1] < c[i] * 1.02,
     "next open below signal close": lambda k, t, ix, o, c, i: o[i + 1] < c[i]}
for lab, f in F.items():
    q = [(ix[i + 1], ix[i + n], ("30 +" in k) * -1, t, bracket(o, h, l, c, i, 21, .2, -9), pd.Series(c[i + 1:i + n + 1] / o[i + 1], ix[i + 1:i + n + 1]))
         for pit, k, t, ix, o, h, l, c, i, *_ in S if pit and "25" not in k and f(k, t, ix, o, c, i) for n in [days(o, h, l, i, *X)]]
    print(f"{lab:<30} n {len(q):3}  mean {100 * np.mean([x[4] for x in q]):4.1f}%  " + "  ".join(f"N={N:<2} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (7, 10) for r in [sim(q, N, .002, spy, True, True)]))

print("\nPIT shorter holds, no RSI<25 (idle in SPY)")
for H in (5, 10, 15, 21):
    print(f"{f'+20 or {H}d':<26}", port(fx(.2, H)))
    print(f"{f'+10 or {H}d':<26}", port(fx(.1, H)))

print("\nPIT size by market trend, no RSI<25, +20 / 21d (idle in SPY)")
q = [(ix[i + 1], ix[i + n], ("30 +" in k) * -1, t, bracket(o, h, l, c, i, 21, .2, -9), pd.Series(c[i + 1:i + n + 1] / o[i + 1], ix[i + 1:i + n + 1]))
     for pit, k, t, ix, o, h, l, c, i, *_ in S if pit and "25" not in k for n in [days(o, h, l, i, *X)]]
for lo, hi in [(1, 1), (.5, 1), (.5, 1.5), (1, 1.5), (1, 2), (.5, 2)]:
    w = {(x[3], x[0]): lo if up200.asof(x[0] - pd.Timedelta(days=1)) else hi for x in q}   # trend at the signal close, not the entry day's
    print(f"SPY>200d x{lo}, below x{hi}   " + "  ".join(f"N={N:<2} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (7, 10) for r in [sim(q, N, .002, spy, True, True, w=w)]))

print("\nPIT RSI<25 at a fraction of a slot (+20 / 21d, ranked, idle in SPY)")
q = [(ix[i + 1], ix[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, bracket(o, h, l, c, i, 21, .2, -9), pd.Series(c[i + 1:i + n + 1] / o[i + 1], ix[i + 1:i + n + 1]))
     for pit, k, t, ix, o, h, l, c, i, *_ in S if pit for n in [days(o, h, l, i, *X)]]
for f in (0, .33, .5, 1):
    w = {(x[3], x[0]): f for x in q if x[2] == -2}
    qq = [x for x in q if f or x[2] != -2]
    print(f"RSI<25 x{f:<4} " + "  ".join(f"N={N:<2} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (7, 10) for r in [sim(qq, N, .002, spy, True, True, w=w)]))

q = [x for x in q if x[2] != -2]
for m in (100, 150, 200):
    tp = (1 + S0.pct_change().fillna(0) * (S0 > S0.rolling(m).mean()).shift().fillna(False)).cumprod().loc["2017":]   # SPY while above its m-day average, else cash
    print(f"PIT no RSI<25 idle in SPY above {m}d, else cash " + "  ".join(f"N={N:<2} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (5, 7, 10, 15) for r in [sim(q, N, .002, spy, tp, True)]))
print("PIT no RSI<25 idle in SPY always            " + "  ".join(f"N={N:<2} {r[1]:5.1f}% {r[2]:4.0f}%" for N in (5, 7, 10, 15) for r in [sim(q, N, .002, spy, True, True)]))
