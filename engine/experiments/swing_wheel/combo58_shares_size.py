"""Shares leg size in the 58.1% mix: 2% (live) vs 3% per trade and the grid around it (user 2026-12-25: "shares leg 2% -> 3% ... test").
Rest of the mix fixed (combo58_shares_entry.py), pullback10 trades only. Checks: size grid IS / OOS, IS-picked size, drop best
trades, per year, worst days / months, peak gross exposure (stack 1 + shares open trades x size), bootstrap of trades 3% vs 2%.
Usage: python -m engine.experiments.swing_wheel.combo58_shares_size > engine/reports/combo58_shares_size.txt"""
import numpy as np
import pandas as pd
src = open('engine/experiments/swing_wheel/combo58_shares_luck.py').read()
exec(src[:src.index("R = {")])

TT, M = mat(V['pullback10'])
mixp = lambda P, p: S.G + p * 10 * P + .1 * S.bb + .4 * S.nb - (p * 10 + .5) * .005 / 252   # p = size per trade; M rows are 10% per trade
P = pd.Series(M.sum(0), ix)
nopen = pd.Series((M != 0).sum(0), ix)                               # trades with a move that day ~ open trades
print(f"{len(TT)} trades; open trades per day: median {nopen[nopen > 0].median():.0f}, p95 {nopen.quantile(.95):.0f}, max {nopen.max()}")

print("\nsize per trade | full CAGR / Sharpe / DD | IS CAGR / Sharpe / DD | OOS CAGR / Sharpe / DD | worst day | worst month | peak shares gross")
G = {}
for p in (0, .01, .02, .025, .03, .04, .05):
    e = mixp(P, p); x = e + bill; G[p] = (cagr(x[IS]), mdd(x[IS]))
    mo = (1 + x).groupby(ix.to_period('M')).prod() - 1
    print(f"  {p:4.1%}  {cagr(x):6.1%} {sh(e):4.2f} {mdd(x):6.1%} | {cagr(x[IS]):6.1%} {sh(e[IS]):4.2f} {mdd(x[IS]):6.1%} | "
          f"{cagr(x[~IS]):6.1%} {sh(e[~IS]):4.2f} {mdd(x[~IS]):6.1%} | {x.min():+6.1%} | {mo.min():+6.1%} | {p * nopen.max():4.0%}")
ok = [p for p, (c, d) in G.items() if d >= -.12]
print(f"IS-picked size (max IS CAGR with IS DD >= -12%): {max(ok, key=lambda p: G[p][0]):.1%}")

print("\ndrop best trades (full CAGR / Sharpe / DD, OOS CAGR): 2% vs 3%")
for n in (0, 10, 20):
    keep = TT.r.drop(TT.r.nlargest(n).index).index; Pk = pd.Series(M[keep].sum(0), ix)
    out = []
    for p in (.02, .03):
        e = mixp(Pk, p); x = e + bill
        out.append(f"{cagr(x):6.1%} {sh(e):4.2f} {mdd(x):6.1%} | OOS {cagr(x[~IS]):6.1%}")
    print(f"  drop best {n:2d}: 2% {out[0]}   ||   3% {out[1]}")

print("\nCAGR by year: 2% / 3% / difference | max DD 2% / 3%")
for y in sorted(set(ix.year)):
    m = ix.year == y; a, b = (mixp(P, p)[m] + bill[m] for p in (.02, .03))
    print(f"  {y}: {cagr(a):6.1%} / {cagr(b):6.1%} / {cagr(b) - cagr(a):+5.1%} | {mdd(a):6.1%} / {mdd(b):6.1%}")

rng = np.random.default_rng(0); D = []
for _ in range(2000):
    Pb = pd.Series(M[rng.integers(0, len(M), len(M))].sum(0), ix)
    a, b = mixp(Pb, .02), mixp(Pb, .03)                              # same draw for both sizes: paired
    D.append((cagr(b + bill) - cagr(a + bill), sh(b) - sh(a), mdd(b + bill) - mdd(a + bill), cagr(b[~IS] + bill[~IS]) - cagr(a[~IS] + bill[~IS])))
D = np.array(D)
print("\nbootstrap of trades (2000 paired draws), 3% minus 2%: share > 0, p5 .. p95")
for i, n in enumerate(('full CAGR', 'full Sharpe', 'max DD', 'OOS CAGR')):
    print(f"  {n:11s} {(D[:, i] > 0).mean():4.0%}  {np.quantile(D[:, i], .05):+.3f} .. {np.quantile(D[:, i], .95):+.3f}")

print("\nclustered entries: days with many open shares trades (gross = open trades x size, on top of the stack)")
for k in (20, 34, 50):
    d = nopen[nopen >= k]
    print(f"  >= {k} open ({k * .02:.0%} at 2%, {k * .03:.0%} at 3%): {len(d)} days, {d.index.min().date() if len(d) else '-'} .. {d.index.max().date() if len(d) else '-'}")
print(f"  peak day {nopen.idxmax().date()}; ex-2020 CAGR 2% / 3%: {cagr((mixp(P, .02) + bill)[ix.year != 2020]):.1%} / {cagr((mixp(P, .03) + bill)[ix.year != 2020]):.1%}, "
      f"Sharpe {sh(mixp(P, .02)[ix.year != 2020]):.2f} / {sh(mixp(P, .03)[ix.year != 2020]):.2f}")
