"""Round 13: volatility-sized index position + .30-delta ~28-day puts from spare cash when VIX>25.
Weekly: want exposure w = min(cap, 20 / 20d realized vol). Puts already sold keep their cash locked until expiry, so
capital C is unavailable; exposure above the free capital is reached with a 3x fund slice (cap 1.5) or not at all (cap 1).
New puts each week use at most a quarter of capital and only cash left after the index position. No margin.
All signals (VIX, realized vol) are from the PREVIOUS close. Costs: puts sold at bid + $0.65, 2bp of index turnover,
3x fund 0.95%/yr + 0.4% financing spread. T-bill interest on cash, dividends included.
Usage: python vix_combo.py OPT_REPO DATA_DIR TICKER(QQQ|SPY)"""
import sys, pathlib, numpy as np, pandas as pd
TK = sys.argv[3]; src = (pathlib.Path(__file__).parent / "vix_alloc.py").read_text().split("B = {}")[0]
if TK == "SPY": src = src.replace('load("QQQ"), load("QQQ", True)', 'load("SPY"), load("SPY", True)').replace("/qqq/", "/spy/").replace('load("VXN")', 'load("VIX")').replace('"2011-03-23"', '"2012-06-01"')
exec(compile(src, "alloc", "exec"))
TG = 20 if TK == "QQQ" else 15; RV = (np.log(U).diff().rolling(20).std() * 252**.5 * 100).shift(1)
def sim(E_, w, flag, puts=True):
    """returns excess daily returns, exposure path, put collateral path. flag: per-entry bool; w: per-entry wanted exposure."""
    ix, ent, xi, P = E_; T = len(ix); r = UA.reindex(ix).pct_change().fillna(0).values - RF.reindex(ix).values; out = np.zeros(T); ex = np.zeros(T); col = np.zeros(T); live = []; cur = 0.
    for j, i in enumerate(ent):
        live = [(x, z) for x, z in live if x > i]; C = sum(z for _, z in live); free = 1 - C
        cap = CAP; wt = min(w[j], cap); e = wt if (cap > 1) else min(wt, free); e = min(e, 3 * free); a = max(0, (e - free) / 2); used = min(e, free) if a == 0 else free
        if puts and flag[j]:
            z = min(.25, max(0, free - used))
            if z > .005 and P["put.30"][j].any(): out += z * P["put.30"][j]; live.append((xi[j], z))
        n = ent[j + 1] if j + 1 < len(ent) else T - 1
        out[i+1:n+1] += e * r[i+1:n+1] - a * (.0095 + .008) / 252; out[i+1] -= abs(e - cur) * 2e-4; cur = e; ex[i+1:n+1] = e; col[i+1:n+1] = sum(z for _, z in live)
    return out, ex, col
rng = np.random.default_rng(0)
def block(lab, E_, splits):
    global CAP
    ix, ent, xi, P = E_; rf = RF.reindex(ix).values; rv = RV.reindex(ix).bfill().values[ent]; v = VIX.reindex(ix).bfill().values[ent]; hi = v > 25; w = TG / rv; h = UA.reindex(ix).pct_change().fillna(0).values - rf
    ms = [(ix >= a) & (ix < b) for a, b in splits]; print(f"\n=== {TK} {lab}: weeks {len(ent)}, VIX>25 {hi.sum()}  | " + " | ".join(f"{a}..{b}" for a, b in splits))
    show = lambda n, e, x="": print(f"  {n:46}", " | ".join("%5.1f %5.2f %5.0f" % tuple(met(e[m], rf[m])[0]) for m in ms), x)
    show("HOLD", h)
    for CAP in (1.0, 1.5):
        z0, e0, _ = sim(E_, w, hi, False); show(f"sized only, cap {CAP}", z0, f"avg expo {e0.mean():.2f}")
        z1, e1, c1 = sim(E_, w, hi); k = c1 > 0; show(f"sized + puts VIX>25, cap {CAP}", z1, f"avg expo {e1.mean():.2f}, puts open {k.mean():.0%} of days, avg collateral then {c1[k].mean() if k.any() else 0:.0%}")
        z2, _, c2 = sim(E_, w, np.ones(len(ent), bool)); show(f"sized + puts any VIX, cap {CAP}", z2)
        z3, _, _ = sim(E_, w, ~hi); show(f"sized + puts VIX<=25 only, cap {CAP}", z3)
        sh = lambda z: z.mean() / z.std() * 252**.5; ps = np.array([sh(sim(E_, w, np.roll(hi, o))[0]) for o in rng.integers(8, len(ent) - 8, 200)])
        d = z1 - z0; bl = 60; n = len(d); B = []
        for _ in range(1000): i = (rng.integers(0, n, n // bl + 1)[:, None] + np.arange(bl)).ravel()[:n] % n; B.append(sh(z1[i]) - sh(z0[i]))
        print(f"    adding puts: {d.mean() * 25200:+.2f}%/yr, Sharpe {sh(z1) - sh(z0):+.3f} (90% range {np.percentile(B, 5):+.2f}..{np.percentile(B, 95):+.2f}); random-date puts as good: {(ps >= sh(z1)).mean():.2f}; gain vs hold Sharpe {sh(z1) - sh(h):+.2f}")
        if CAP == 1.5: S = pd.DataFrame({"combo": z1 + rf, "sized": z0 + rf, "hold": h + rf}, ix); print((100 * (S.groupby(ix.year).apply(lambda q: (1 + q).prod() - 1))).round(1).T.to_string())
block("REAL quotes", real(28), [("2011", "2019"), ("2019", "2026"), ("2011", "2026")] if TK == "QQQ" else [("2012", "2019"), ("2019", "2026"), ("2012", "2026")])
if TK == "QQQ":
    block("MODELLED options", model(28), [("2001", "2007-07"), ("2007-07", "2011-03-23"), ("2001", "2011-03-23")])
if TK == "QQQ":
    print("\ncombo minus HOLD, Sharpe gain 5/50/95% (60-day block bootstrap) and share <= 0")
    a, b = real(28), model(28); f = lambda z: z.mean(-1) / z.std(-1) * 252**.5
    for CAP in (1.0, 1.5):
        o = []
        for E_ in (b, a):
            ix, ent, xi, P = E_; o.append((sim(E_, TG / RV.reindex(ix).bfill().values[ent], VIX.reindex(ix).bfill().values[ent] > 25)[0], UA.reindex(ix).pct_change().fillna(0).values - RF.reindex(ix).values))
        for lab, z, h in (("2011-25 real", *o[1]), ("2001-25 joined", np.r_[o[0][0], o[1][0]], np.r_[o[0][1], o[1][1]])):
            n = len(z); G = [(lambda i: f(z[i]) - f(h[i]))((rng.integers(0, n, n // 60 + 1)[:, None] + np.arange(60)).ravel()[:n] % n) for _ in range(2000)]; print(f"  cap {CAP} {lab}: {np.percentile(G, [5, 50, 95]).round(2)} {np.mean(np.array(G) <= 0):.2f}")
