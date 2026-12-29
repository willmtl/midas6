"""Confirmation of the 12-month strength filter: same rule, same filter (top half of its own list, 252d return skipping 21), on stocks ranked 101-300 by
prior-year dollar volume, never used to find it. Plus a max-statistic permutation test over all filters on the original trades.
usage: confirm.py <panel.npz> <midas6 checkout> <fourpct_trades.csv>"""
import sys, os, numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fourpct.py")).read()
src = src.replace("np.argsort(-m)[:100]", "np.argsort(-m)[LO:HI]").replace("] = True\nq =", "] = True\nrk &= p.mem\nq =").split('print("each period')[0]
def build(lo, hi): g = dict(__file__=__file__, LO=lo, HI=hi); exec(src, g); return g["L"]
rng = np.random.default_rng(0); PR = ("2010-16", "2017-23", "2024-26")
def boot(L, m):
    G = [g.values.astype(float) for _, g in L.assign(f=m, mm=L.sig.dt.to_period("M")).groupby("mm")[["r", "f"]]]; d = lambda x: x[x[:, 1] == 1, 0].mean() - x[x[:, 1] == 0, 0].mean()
    B = np.array([d(np.concatenate([G[i] for i in rng.integers(0, len(G), len(G))])) for _ in range(3000)]); return d(np.concatenate(G)), *np.nanquantile(B, [.05, .95]), 100 * np.nanmean(B <= 0)
for lo, hi in ((100, 200), (200, 300), (100, 300)):
    L = build(lo, hi); m = (L.rs12 >= .5).values; print(f"\nranks {lo+1}-{hi}: {len(L)} trades, {L.sig.dt.to_period('M').nunique()} months; strong minus weak %.1f, 90%% %.1f to %.1f, P(<=0) %.0f%%" % boot(L, m))
    for q in PR: s = L.p == q; print("  %s strong n %3d mean %5.1f median %5.1f big loss %2.0f%% | weak n %3d mean %5.1f median %5.1f big loss %2.0f%%" % (q, *sum(([len(x), x.mean(), x.median(), (x <= -10).mean() * 100] for x in (L.r[s & m], L.r[s & ~m])), [])))
T = pd.read_csv(sys.argv[3], parse_dates=["sig"]); mm = T.sig.dt.to_period("M").astype(str).values
F = np.column_stack([T.rs3 >= .5, T.rs3 < .2, T.rs12 >= .5, T.sec_top, T.big_run, T.iwm_lags]).astype(float); r = T.r.values
def tst(f, r):
    a, b = r[f == 1], r[f == 0]; return abs(a.mean() - b.mean()) / (a.var() / len(a) + b.var() / len(b)) ** .5
obs = np.array([tst(F[:, j], r) for j in range(6)]); u = np.unique(mm); idx = {x: np.flatnonzero(mm == x) for x in u}; mx = []
for _ in range(3000):   # shuffle whole months of returns against the filters: keeps crash clusters together
    o = np.concatenate([idx[x] for x in rng.permutation(u)]); mx.append(max(tst(F[:, j], r[o]) for j in range(6)))
print("\noriginal 260 trades, luck test over the 6 filters together:"); [print("  %-22s t %.2f  adjusted p %.2f" % (n, t, np.mean(np.array(mx) >= t))) for n, t in zip(["3m top half", "3m bottom fifth", "12m top half", "strong sector", "doubled before", "IWM lags"], obs)]
