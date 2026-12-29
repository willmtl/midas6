"""Checks of the two filters that held in fourpct.py. usage: leads.py <panel.npz> <fourpct_trades.csv>"""
import sys, numpy as np, pandas as pd, port
p = port.load(sys.argv[1]); L = pd.read_csv(sys.argv[2], parse_dates=["sig"]); D = p.days; n = len(D); rng = np.random.default_rng(0); C = pd.DataFrame(p.c)
q, w = (pd.Series(p.etf[x][1]) for x in ("QQQ", "IWM")); L["m"] = L.sig.dt.to_period("M").astype(str); PR = ("2010-16", "2017-23", "2024-26")
def test(lab, m):
    m = np.asarray(m); G = [g.values for _, g in L.assign(f=m).groupby("m")[["r", "f"]]]; d = lambda x: x[x[:, 1] == 1, 0].mean() - x[x[:, 1] == 0, 0].mean()
    A = np.concatenate(G).astype(float); B = []
    for _ in range(3000):
        x = np.concatenate([G[i] for i in rng.integers(0, len(G), len(G))]).astype(float); B.append(d(x))
    s = [L[m & (L.p == k)].r.mean() - L[~m & (L.p == k)].r.mean() for k in PR]; print(lab.ljust(40), "n %3d/%3d diff %5.1f  90%% %5.1f to %5.1f  P(<=0) %2.0f%% | by period" % (m.sum(), (~m).sum(), d(A), *np.nanquantile(B, [.05, .95]), 100 * np.nanmean(np.array(B) <= 0)), np.round(s, 1))
k, i = L.k.values, L.i.values
print("DIFFERENCE IN MEAN RETURN PER TRADE, months resampled as blocks")
for h, sk in ((126, 0), (252, 0), (252, 21), (189, 0)):
    x = (C.shift(sk) / C.shift(h) - 1).values; rk = np.array([(x[a][p.elig[a]] < x[a, b]).mean() for a, b in zip(i, k)]); qq = (q.shift(sk) / q.shift(h) - 1).values
    test(f"{h}d return (skip {sk}): above trade median", rk >= np.median(rk)); test(f"{h}d return (skip {sk}): beats QQQ", x[i, k] > qq[i])
    if (h, sk) == (252, 21): L["str"] = rk
test("12m strength top half (as found)", L.rs12 >= .5); test("12m strength top third", L.rs12 >= 2 / 3)
for h in (10, 20, 40, 63): test(f"IWM lags QQQ over {h}d", ((w / w.shift(h)) < (q / q.shift(h))).values[i])
dd = (q / q.rolling(252).max() - 1).values[i]; test("QQQ itself >= 10% off its high", dd <= -.10); test("12m strength top half, within QQQ dd split", (L.rs12 >= .5))
print("within same month, strong minus weak:", round(L.assign(s=L.rs12 >= .5).groupby(["m", "s"]).r.mean().unstack().dropna().pipe(lambda x: x[True] - x[False]).mean(), 1), "months", len(L.assign(s=L.rs12 >= .5).groupby(["m", "s"]).r.mean().unstack().dropna()))
def acct(size, prio=None, slots=5, base=.06, start="2010-01-01", end=None):
    """daily account: only this sleeve, idle cash 0; size(row)->multiple of 6%; first come first served, ties by prio"""
    T = L.assign(z=size, pr=0 if prio is None else prio).sort_values(["j", "pr"], ascending=[True, False]); r = np.zeros(n); busy = []; cnt = 0; ex = np.zeros(n)
    for x in T.itertuples():
        busy = [b for b in busy if b > x.j]
        if len(busy) >= slots or x.z == 0: continue
        e, m = x.j + 1, int(x.hold); busy.append(x.j + m); path = np.append(p.cf[e:e + m - 1, x.k], p.o[e, x.k] * (1 + x.r / 100)) / p.o[e, x.k]
        r[e:e + m] += base * x.z * np.diff(np.r_[1, path]); ex[e:e + m] += base * x.z; cnt += 1
    s = pd.Series(r, D); return s, cnt, ex.mean()
strong = (L.rs12 >= .5).values; lag = L.iwm_lags.values.astype(bool); O = np.ones(len(L))
print("\nSLEEVE ONLY, 5 slots x 6% of equity (return is on the whole account): %/yr and Sharpe by period, avg exposure")
for lab, z, pr in (("live, first come", O, None), ("live, strongest 12m first on ties", O, L.rs12), ("weak names half size", np.where(strong, 1, .5), None), ("strong 1.5x, weak 0.5x", np.where(strong, 1.5, .5), None),
                   ("strong only", strong * 1., None), ("strong only at 2x", strong * 2., None), ("skip when IWM leads QQQ", lag * 1., None), ("everything 1.25x (size control)", O * 1.25, None)):
    s, c, e = acct(z, pr); o = []
    for a, b in (("2010", "2016"), ("2017", "2023"), ("2024", "2026")): x = s[a:b]; g = (1 + x).cumprod(); o.append("%5.2f%% / %.2f / dd %5.1f" % (x.mean() * 25200, x.mean() / x.std() * 252 ** .5, (g / g.cummax() - 1).min() * 100))
    print(lab.ljust(36), " | ".join(o), "| trades %d, exposure %.1f%%, yield on money used %.0f%%/yr" % (c, e * 100, s.mean() * 252 / e * 100))
