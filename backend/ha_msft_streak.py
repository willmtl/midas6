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


def table(rows, label):
    n = len(rows)
    if not n:
        return
    p = [sum(L >= x for L in rows) / n * 100 for x in XS]
    print(f"{label:<16}{n:>5}  " + "".join(f"{v:>6.0f}" for v in p) + f"  {sum(rows)/n:>5.1f}")


for name, lo in [("all", 0), ("last 10y", len(d) - 2520)]:
    print(f"\n{T} {name}  {d.index[max(lo,0)].date()}..{d.index[-1].date()}  P(green run >= X), %")
    print(f"{'after reds':<16}{'n':>5}  " + "".join(f"{'X='+str(x):>6}" for x in XS) + "   mean")
    g = [(L, runs[k - 1][1]) for k, (gr, L, st) in enumerate(runs) if gr and k > 0 and st >= lo]
    table([L for L, _ in g], "any (baseline)")
    for n in [1, 2, 3, 4, 5, 6, 8, 10]:
        table([L for L, r in g if r >= n], f">= {n} red")
