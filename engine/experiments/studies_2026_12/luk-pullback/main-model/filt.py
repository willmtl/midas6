"""Strength / volume filters inside the rebuilt main model. usage: filt.py <midas6> <in.pkl> [btc.csv]"""
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.py")).read().split('if __name__')[0])
F = {"strong only": S, "volume only": V, "both": S & V, "skip only if both fail": S | V}; rng = np.random.default_rng(0); PART = os.environ.get("PART", "")
print("trades %d (2020-23 %d); per trade %%: " % (len(P), (P.d_in < "2024").sum()), {k: "%d kept %.1f, dropped %.1f" % (f.sum(), P.r[f].mean() * 100, P.r[~f].mean() * 100) for k, f in F.items()})
print("%-46s all: CAGR Sharpe DD | 2020-23 | 2024-26 | without its 10 best days" % ""); e0, c0, N0, u0 = model(ALL, ALL); b = show("live rule", e0, "| trades %d, in use %.1f%%" % (c0, N0 * 100)); obs = {}; IDX = []
for _ in range(1000):
    j = np.empty(n, int); s_ = rng.integers(n, size=n); new = rng.random(n) < 1 / 20; j[0] = s_[0]
    for t in range(1, n): j[t] = s_[t] if new[t] else (j[t - 1] + 1) % n
    IDX.append(j)
def run(on, how):
    if how == "everywhere": return model(on, on)
    if how == "shares sleeve only": return model(on, ALL)
    z = np.full(len(P), N0 / max(leg(on)[1].mean(), 1e-9)); return model(on, on, z)          # same average money in the shares sleeve
HOW = ("everywhere", "shares sleeve only", "everywhere, same money")
for how in HOW:
    for k, f in F.items():
        e, c, N, u = run(f, how); s = st(e); d = np.array([sh(e[j]) - sh(e0[j]) for j in IDX]); dc = np.array([cg((e + bill)[j]) - cg((e0 + bill)[j]) for j in IDX]); obs[how, k] = s
        ok = all(s[i] > b[i] for i in (3, 4, 6, 7, 9, 10)); show(k + ", " + how, e, "| trades %d, in use %.1f%%, peak %.0f%% | beats live in %.0f%% (Sharpe) %.0f%% (CAGR) of resamples | repo pass test: %s" % (c, N * 100, u * 100, (d > 0).mean() * 100, (dc > 0).mean() * 100, "PASS" if ok else "fail"))
def luck(name, draw, m):
    Z = {k: [] for k in obs}; C_ = {k: [] for k in obs}
    for _ in range(m):
        a, v = draw(); L_ = {"strong only": a, "volume only": v, "both": a & v, "skip only if both fail": a | v}
        for h, k in obs: s = st(run(L_[k], h)[0]); Z[h, k].append(s[1]); C_[h, k].append(s[0])
    Z, C_ = pd.DataFrame(Z), pd.DataFrame(C_); print("\n" + name)
    for k in obs: print("  %-52s random labels: median CAGR %.1f Sharpe %.2f; chance of doing this well: CAGR %.0f%%, Sharpe %.0f%%" % (", ".join(k[::-1]), C_[k].median(), Z[k].median(), (C_[k] >= obs[k][0]).mean() * 100, (Z[k] >= obs[k][1]).mean() * 100))
    print("  best Sharpe of all %d variants: %.0f%%; best CAGR: %.0f%%" % (len(obs), (Z.max(axis=1) >= max(v[1] for v in obs.values())).mean() * 100, (C_.max(axis=1) >= max(v[0] for v in obs.values())).mean() * 100))
m = len(P)
if PART in ("", "1"): luck("labels shuffled across trades (300 draws)", lambda: (S[rng.permutation(m)], V[rng.permutation(m)]), 300)
if PART in ("", "2"): luck("labels slid along the calendar, keeping their clusters (300 draws)", lambda: (np.roll(S, rng.integers(5, m - 5)), np.roll(V, rng.integers(5, m - 5))), 300)
