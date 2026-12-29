"""Round 9: is the high-VIX result on real quotes robust? Usage: python vix_real_checks.py REAL_CSV DATA_DIR TICKER"""
import sys, json, numpy as np, pandas as pd
R = pd.read_csv(sys.argv[1], parse_dates=["d", "x"]); D, T = sys.argv[2:4]
def load(n):
    r = json.load(open(f"{D}/{n}.json"))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(np.array(r["timestamp"]) + r["meta"]["gmtoffset"], unit="s").normalize(), dtype=float).dropna(); return s[~s.index.duplicated()]
u, v = load(T), load("VIX").shift(1); u = u[(u.index >= R.d.min()) & (u.index <= R.d.max())]; wk = u.index.to_period("W")
al = u.index[np.r_[wk[:-1] != wk[1:], True]]; ms = al.difference(R.d); print(f"\n### {T}: weeks {len(al)} missing {len(ms)}; missing with VIX>30: {(v.reindex(ms) > 30).sum()}, >25: {(v.reindex(ms) > 25).sum()}; by year {pd.Series(ms.year).value_counts().sort_index().to_dict()}")
R["y"] = R.d.dt.year; C = ["put0.30", "cc.30", "stock"]
for th in (25, 30):
    H = R[R.vix > th]; sp = (H.d.diff().dt.days.fillna(999) > 60).cumsum(); E = H.groupby(sp).agg(start=("d", "min"), n=("d", "size"), **{c: (c, "mean") for c in C})
    print(f"VIX>{th}: {len(E)} separate spells; spell-average put {E['put0.30'].mean():.2f} cc {E['cc.30'].mean():.2f} stock {E.stock.mean():.2f}; stock beat cc in {(E.stock > E['cc.30']).sum()}/{len(E)}; put positive {(E['put0.30'] > 0).sum()}/{len(E)}")
    if th == 25: print(E.round(1).to_string())
    print("  leave one year out, stock-cc edge vs all weeks:", {int(y): round((H[H.y != y].stock - H[H.y != y]["cc.30"]).mean() - (R[R.y != y].stock - R[R.y != y]["cc.30"]).mean(), 2) for y in H.y.unique()})
    print("  leave one year out, put.30 vs all weeks:", {int(y): round(H[H.y != y]["put0.30"].mean() - R[R.y != y]["put0.30"].mean(), 2) for y in H.y.unique()})
def eq(y, w):
    k = y.notna(); p = (y * w / 400)[k].groupby(R.x[k]).sum(); e = (1 + p).cumprod(); yr = (R.x.max() - R.d.min()).days / 365.25
    a = 100 * (e.iloc[-1]**(1 / yr) - 1); m = p.resample("28D").sum(); return a, 100 * (e / e.cummax().clip(lower=1) - 1).min(), m.mean() / m.std() * 13**.5
print("strategy: cagr / worst drop / sharpe-like")
f = lambda n, y, w: print(f"  {n:52} %.1f / %.0f / %.2f" % eq(y, w))
P, CC, S = R["put0.30"], R["cc.30"], R.stock; one = pd.Series(1., R.index)
for th in (25, 30):
    h = R.vix > th; w = .5 + .5 * h
    f(f"puts: half size, full when VIX>{th}", P, w); f("  same average size always", P, one * w.mean())
    f(f"covered calls, no call sold when VIX>{th}", CC.where(~h, S), one)
    f("  no call on random-date weeks (mean of all shifts)", CC, one) if False else None
    z = np.array([eq(CC.where(~pd.Series(np.roll(h.values, i), R.index), S), one)[0] for i in range(8, len(R) - 8, 3)]); print(f"    random-date versions of that: median {np.median(z):.1f}, share at least as good {np.mean(z >= eq(CC.where(~h, S), one)[0]):.2f}")
f("covered calls always", CC, one); f("stock always", S, one); f("puts always", P, one)
for a, b in (("2011", "2018"), ("2018", "2026")) if T == "QQQ" else (("2008", "2016"), ("2016", "2026")):
    k = (R.d >= a) & (R.d < b); h = k & (R.vix > 25); print(f"  {a}-{b}: VIX>25 n {h.sum()} put {P[h].mean():.2f} vs {P[k].mean():.2f}; stock-cc {(S - CC)[h].mean():.2f} vs {(S - CC)[k].mean():.2f}")
