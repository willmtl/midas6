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
from swing_portfolio import sim
from swing_scanner import ST, scan, pit_top

top = pit_top()
names = sorted(set().union(*top.values()) | {t.replace("-", ".") for t in ST} | {"SPY"})
C = pd.DataFrame(list(__import__("core.models", fromlist=["Candle"]).Candle.objects.filter(ticker__in=names, interval="1d")
                      .values_list("ticker", "date", "open", "high", "low", "close")), columns=["t", "d", "o", "h", "l", "c"])
out, tr, S = [], [], []
spy = C[C.t == "SPY"].set_index(pd.to_datetime(C[C.t == "SPY"].d)).c.astype(float).sort_index().loc["2017":]
for t, b in C[C.t != "SPY"].groupby("t"):
    b = b.sort_values("d").set_index(pd.to_datetime(b.d.sort_values()).values).astype({k: float for k in "ohlc"})
    o, h, l, c = b.o.values, b.h.values, b.l.values, b.c.values
    for d, _, k, dd, rr, ret in scan(t, b.c, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= 2017 and i >= 252 and i + 43 <= len(b):
            S.append((t in top.get(d.year, ()), k, t, b.index, o, h, l, c, i, dd, rr, ret))
        if d.year >= 2017 and i >= 252 and i + 22 <= len(b):
            out.append((k, t, d.year, t in top.get(d.year, ()), t.replace(".", "-") in ST, 100 * bracket(o, h, l, c, i, 21, .2, -9)))
            n = days(o, h, l, i, 21, .2, -9)
            tr.append((out[-1][3], out[-1][4], (b.index[i + 1], b.index[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, out[-1][5] / 100,
                                                pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1]))))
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
        _, cg, md = sim(q, 10, .002, spy, True, True)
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
