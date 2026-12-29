"""Both filters in a five-slot account (6% of equity a slot, as the live sleeve), first come first served, 10 bp round trip, idle money earns nothing.
Sizes scaled so average money in use equals the live rule's. Placebo: labels shuffled across trades. usage: account.py <panel.npz> <midas6> <px dir>"""
import sys, os, glob, numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "volume.py")).read().split("A = {}")[0]; exec(src)
import port; p = port.load(sys.argv[1]); D = p.days; n = len(D); W = {"2010-16": ("2010", "2016"), "2017-23": ("2017", "2023"), "2024-26": ("2024", "2026"), "all": ("2010", "2026")}
M = {k: np.asarray((D >= a) & (D <= b + "-12-31")) for k, (a, b) in W.items()}
def prep(L):
    L = L.sort_values(["j", "t"]).reset_index(drop=True); P = []
    for x in L.itertuples(): e, m = x.j + 1, int(x.hold); P.append((x.j, e, m, np.diff(np.r_[1, np.append(p.cf[e:e + m - 1, x.k], p.o[e, x.k] * (1 + x.r / 100)) / p.o[e, x.k]])))
    return L, P
def acct(P, z, slots=5):
    r, ex, busy, c = np.zeros(n), np.zeros(n), [], 0
    for (j, e, m, d), s in zip(P, z):
        busy = [b for b in busy if b > j]
        if s == 0 or len(busy) >= slots: continue
        busy.append(j + m); r[e:e + m] += .06 * s * d; ex[e:e + m] += .06 * s; c += 1
    return r, ex, c
def st(r, k):
    x = r[M[k]]; g = np.cumprod(1 + x); return (g[-1] ** (252 / len(x)) - 1) * 100, x.mean() / x.std() * 252 ** .5, (g / np.maximum.accumulate(np.maximum(g, 1)) - 1).min() * 100
rng = np.random.default_rng(0)
for lo, hi in ((0, 100), (100, 300)):
    L, P = prep(build(lo, hi)); v = np.array([vr.at[d, t] >= 1.3 for d, t in zip(L.sig, L.t)]); s = (L.rs12 >= .5).values; o = np.ones(len(L)); r0, e0, c0 = acct(P, o); mid = (D >= "2010-01-01"); E0 = e0[mid].mean()
    F = {"strong only": s, "volume only": v, "both": s & v, "skip only if both fail": s | v}
    print(f"\nRANKS {lo+1}-{hi}   CAGR % / Sharpe / max drawdown %"); show = lambda lab, r, e, c: print(lab.ljust(34), " | ".join("%s %5.2f %5.2f %5.1f" % (k, *st(r, k)) for k in W), "| trades %d, avg in use %.1f%%, slot %.1f%%, peak %.0f%%" % (c, e[mid].mean() * 100, 6 * z.max(), e.max() * 100))
    z = o; show("live rule", r0, e0, c0); obs = {}
    for lab, f in F.items():
        z = f * 1.; r, e, c = acct(P, z); show(lab + ", 6% slots", r, e, c); z = z * E0 / e[mid].mean(); r, e, c = acct(P, z); show(lab + ", same money as live", r, e, c); obs[lab] = st(r, "all")[1]
    N = {k: [] for k in F}
    for _ in range(400):
        a, b = s[(ix := rng.permutation(len(L)))], v[rng.permutation(len(L))]
        for lab, f in {"strong only": a, "volume only": b, "both": a & b, "skip only if both fail": a | b}.items(): r, e, c = acct(P, f * 1.); N[lab].append(st(r, "all")[1])
    N = pd.DataFrame(N); print("luck: chance a random label gives this Sharpe:", {k: round(float((N[k] >= obs[k]).mean()), 3) for k in F}, "| best of the four:", round(float((N.max(axis=1) >= max(obs.values())).mean()), 3), "| random median", N.median().round(2).to_dict())
