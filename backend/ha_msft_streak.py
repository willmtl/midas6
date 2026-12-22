"""MSFT daily Heikin-Ashi: after N+ red HA candles, the first green arrives.
P(green run lasts >= X candles), by N, vs baseline of all green runs.
Run: deck-stack exec backend -- python ha_msft_streak.py
"""
import sys
import pandas as pd
import yfinance as yf

T = sys.argv[1] if len(sys.argv) > 1 else "MSFT"
d = yf.download(T, period="max", auto_adjust=True, progress=False)
d.columns = d.columns.get_level_values(0)

hc = ((d.Open + d.High + d.Low + d.Close) / 4).values
ho = [(d.Open.iloc[0] + d.Close.iloc[0]) / 2]
for i in range(1, len(d)):
    ho.append((ho[-1] + hc[i - 1]) / 2)
green = hc > pd.Series(ho).values

# run-length encode: list of (is_green, length, start_idx)
runs, s = [], 0
for i in range(1, len(green) + 1):
    if i == len(green) or green[i] != green[s]:
        runs.append((green[s], i - s, s))
        s = i
runs = runs[1:-1]  # drop partial first/last runs

XS = range(1, 11)
PERIODS = [("all", 0), ("last 10y", len(d) - 2520), ("since 2021", d.index.searchsorted(pd.Timestamp("2021-01-01")))]


def table(rows, label):
    n = len(rows)
    if not n:
        return
    p = [sum(L >= x for L in rows) / n * 100 for x in XS]
    print(f"{label:<16}{n:>5}  " + "".join(f"{v:>6.0f}" for v in p) + f"  {sum(rows)/n:>5.1f}")


for name, lo in PERIODS:
    print(f"\n{T} {name}  {d.index[max(lo,0)].date()}..{d.index[-1].date()}  P(green run >= X), %")
    print(f"{'after reds':<16}{'n':>5}  " + "".join(f"{'X='+str(x):>6}" for x in XS) + "   mean")
    g = [(L, runs[k - 1][1]) for k, (gr, L, st) in enumerate(runs) if gr and k > 0 and st >= lo]
    table([L for L, _ in g], "any (baseline)")
    for n in [1, 2, 3, 4, 5, 6, 8, 10]:
        table([L for L, r in g if r >= n], f">= {n} red")

# size of the first green HA body, in ATR(14) units, quintiles
tr = pd.concat([d.High - d.Low, (d.High - d.Close.shift()).abs(), (d.Low - d.Close.shift()).abs()], axis=1).max(axis=1)
body = (hc - pd.Series(ho).values) / tr.rolling(14).mean().values
for name, lo in PERIODS:
    for minred in [1, 3]:
        g = [(L, body[st]) for k, (gr, L, st) in enumerate(runs)
             if gr and k > 0 and st >= max(lo, 14) and runs[k - 1][1] >= minred]
        q = pd.qcut([b for _, b in g], 5, labels=False)
        print(f"\n{T} {name}, first green after >= {minred} red, by body size (ATR) quintile")
        print(f"{'body quintile':<16}{'n':>5}  " + "".join(f"{'X='+str(x):>6}" for x in XS) + "   mean")
        for b in range(5):
            sel = [L for (L, v), qq in zip(g, q) if qq == b]
            vals = [v for (_, v), qq in zip(g, q) if qq == b]
            table(sel, f"Q{b+1} {min(vals):.2f}-{max(vals):.2f}")

# oversold: min Wilder RSI(14) over the 5 days up to the first green
dc = d.Close.diff()
rsi = (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=1 / 14).mean() / (-dc.clip(upper=0)).ewm(alpha=1 / 14).mean()))
rmin = rsi.rolling(5).min().values
for name, lo in PERIODS:
    g = [(L, rmin[st]) for k, (gr, L, st) in enumerate(runs) if gr and k > 0 and st >= max(lo, 30)]
    print(f"\n{T} {name}, first green after >= 1 red, by min RSI(14) in last 5 days")
    print(f"{'RSI14 min':<16}{'n':>5}  " + "".join(f"{'X='+str(x):>6}" for x in XS) + "   mean")
    for a, b in [(0, 30), (30, 40), (40, 50), (50, 101)]:
        table([L for L, v in g if a <= v < b], f"{a}-{min(b, 100)}")

# returns: buy next open after the first green, sell next open after the first red HA
op, cl = d.Open.values, d.Close.values
bh = lambda lo: (cl[-1] / cl[lo]) ** (1 / (len(d) - 1 - lo)) - 1  # buy-and-hold mean daily return
for name, lo in PERIODS:
    g = [(L, st, body[st]) for k, (gr, L, st) in enumerate(runs) if gr and k > 0 and st >= max(lo, 14)]
    q = pd.qcut([b for *_, b in g], 5, labels=False)
    print(f"\n{T} {name}: trade first green to first red, next-open fills, buy-hold {bh(lo)*1e4:.1f} bp/day")
    print(f"{'body quintile':<14}{'n':>5}{'win%':>7}{'avg%':>7}{'days':>6}{'bp/day':>8}{'fwd5d%':>8}")
    for b in list(range(5)) + [None]:
        sel = [(L, st) for (L, st, _), qq in zip(g, q) if b is None or qq == b]
        r = pd.Series([op[st + L + 1] / op[st + 1] - 1 for L, st in sel if st + L + 1 < len(d)])
        f5 = pd.Series([cl[st + 5] / cl[st] - 1 for L, st in sel if st + 5 < len(d)])
        days = sum(L for L, _ in sel) / len(sel)
        print(f"{'all' if b is None else 'Q'+str(b+1):<14}{len(sel):>5}{(r>0).mean()*100:>7.0f}{r.mean()*100:>7.2f}"
              f"{days:>6.1f}{r.mean()/days*1e4:>8.1f}{f5.mean()*100:>8.2f}")

# enter at the second green: next open after it (or its close), sell next open after the first red
for name, lo in PERIODS:
    g = [(L, st, body[st]) for k, (gr, L, st) in enumerate(runs) if gr and k > 0 and st >= max(lo, 14)]
    q = pd.qcut([b for *_, b in g], 5, labels=False)
    print(f"\n{T} {name}: buy at 2nd green, sell next open after first red, buy-hold {bh(lo)*1e4:.1f} bp/day")
    print(f"{'1st body q':<12}{'n':>5}{'win%':>7}{'avg% open':>11}{'avg% close':>12}{'days':>6}{'bp/day':>8}")
    for b in list(range(5)) + [None]:
        sel = [(L, st) for (L, st, _), qq in zip(g, q) if (b is None or qq == b) and L >= 2 and st + L + 1 < len(d)]
        r = pd.Series([op[st + L + 1] / op[st + 2] - 1 for L, st in sel])
        rc = pd.Series([op[st + L + 1] / cl[st + 1] - 1 for L, st in sel])
        days = sum(L - 1 for L, _ in sel) / len(sel)
        print(f"{'all' if b is None else 'Q'+str(b+1):<12}{len(sel):>5}{(r>0).mean()*100:>7.0f}{r.mean()*100:>11.2f}"
              f"{rc.mean()*100:>12.2f}{days:>6.1f}{r.mean()/days*1e4:>8.1f}")

# same trade, grouped by the size of the second green's body
for name, lo in PERIODS:
    g = [(L, st, body[st + 1]) for k, (gr, L, st) in enumerate(runs)
         if gr and k > 0 and L >= 2 and st >= max(lo, 14) and st + L + 1 < len(d)]
    q = pd.qcut([b for *_, b in g], 5, labels=False)
    print(f"\n{T} {name}: buy next open after 2nd green, by 2nd green body (ATR), buy-hold {bh(lo)*1e4:.1f} bp/day")
    print(f"{'2nd body q':<18}{'n':>5}{'win%':>7}{'avg%':>7}{'days':>6}{'bp/day':>8}{'P(3rd grn)':>11}")
    for b in list(range(5)) + [None]:
        sel = [(L, st, v) for (L, st, v), qq in zip(g, q) if b is None or qq == b]
        r = pd.Series([op[st + L + 1] / op[st + 2] - 1 for L, st, _ in sel])
        days = sum(L - 1 for L, *_ in sel) / len(sel)
        vs = [v for *_, v in sel]
        lab = "all" if b is None else f"Q{b+1} {min(vs):.2f}-{max(vs):.2f}"
        print(f"{lab:<18}{len(sel):>5}{(r>0).mean()*100:>7.0f}{r.mean()*100:>7.2f}{days:>6.1f}"
              f"{r.mean()/days*1e4:>8.1f}{sum(L >= 3 for L, *_ in sel)/len(sel)*100:>11.0f}")

# having seen k greens, chance the next candle is green too, and greens still to come on average
for name, lo in PERIODS:
    Ls = pd.Series([L for gr, L, st in runs if gr and st >= lo])
    print(f"\n{T} {name}: after k greens, P(next green) %, mean greens left")
    print(f"{'k':<4}{'n':>6}{'P%':>6}{'left':>6}")
    for k in range(1, 13):
        s = Ls[Ls >= k]
        print(f"{k:<4}{len(s):>6}{(s > k).mean()*100:>6.0f}{(s - k).mean():>6.1f}")

# after k greens: price % from the k-th green's close to the next open after the first red
for name, lo in PERIODS:
    rs = [(L, st) for gr, L, st in runs if gr and st >= lo and st + L + 1 < len(d)]
    print(f"\n{T} {name}: after k greens, price % from k-th green close to exit (next open after red), buy-hold {bh(lo)*1e4:.1f} bp/day")
    print(f"{'k':<4}{'n':>6}{'avg%':>7}{'med%':>7}{'win%':>6}{'days':>6}{'bp/day':>8}")
    for k in range(1, 11):
        s = [(L, st) for L, st in rs if L >= k]
        r = pd.Series([op[st + L + 1] / cl[st + k - 1] - 1 for L, st in s])
        days = sum(L - k + 1 for L, _ in s) / len(s)
        print(f"{k:<4}{len(s):>6}{r.mean()*100:>7.2f}{r.median()*100:>7.2f}{(r>0).mean()*100:>6.0f}{days:>6.1f}{r.mean()/days*1e4:>8.1f}")

# events like 2026-06-29: 2nd green after a long red streak, deep in a drawdown, after oversold, 1st green a big up day
dd = (d.Close / d.Close.rolling(252).max() - 1).values  # NaN in the first year: no full 252d high yet
chg = d.Close.pct_change().values
def events(minred, maxdd, maxrsi, minup):
    return [(L, st) for k, (gr, L, st) in enumerate(runs) if gr and k > 0 and L >= 2 and st >= 30
            and runs[k - 1][1] >= minred and dd[st] <= maxdd and rmin[st] <= maxrsi and chg[st] >= minup]
for label, args in [("like Jun 29 2026: >=5 red, dd<=-20%, RSI<=30, 1st green >=+3%", (5, -.20, 30, .03)),
                    ("looser: >=3 red, dd<=-15%, RSI<=35, 1st green >=+2%", (3, -.15, 35, .02)),
                    ("drawdown only: >=3 red, dd<=-20%", (3, -.20, 101, -1))]:
    ev = [(L, st) for L, st in events(*args) if st + 22 < len(d)]
    print(f"\n{T} {label}: buy next open after 2nd green, buy-hold {bh(0)*1e4:.1f} bp/day")
    print(f"{'2nd green':<12}{'run':>4}{'HA exit%':>9}{'5d%':>7}{'10d%':>7}{'20d%':>7}")
    rows = []
    for L, st in ev:
        e = op[st + 2]
        rows.append([L, op[st + L + 1] / e - 1 if st + L + 1 < len(d) else float("nan"),
                     cl[st + 6] / e - 1, cl[st + 11] / e - 1, cl[st + 21] / e - 1])
        print(f"{str(d.index[st + 1].date()):<12}{L:>4}" + "".join(f"{v*100:>{w}.1f}" for v, w in zip(rows[-1][1:], (9, 7, 7, 7))))
    r = pd.DataFrame(rows, columns=["run", "ha", "5", "10", "20"])
    if len(r):
        print(f"{'mean':<12}{r.run.mean():>4.1f}" + "".join(f"{r[c].mean()*100:>{w}.1f}" for c, w in zip(["ha", "5", "10", "20"], (9, 7, 7, 7))))
        print(f"{'win%':<16}" + "".join(f"{(r[c] > 0).mean()*100:>{w}.0f}" for c, w in zip(["ha", "5", "10", "20"], (9, 7, 7, 7))))
