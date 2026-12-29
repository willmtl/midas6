"""Round 12: 'own the index unless VIX is 20-25' was spotted AFTER seeing 2011-2025. Check on 1990-2000 and other indexes.
Weekly entry in 4 slices of ~28 days, previous-close VIX, 1bp per trade. Usage: python vix_midzone_check.py OPT_REPO DATA_DIR x"""
import sys, pathlib, numpy as np, pandas as pd
src = (pathlib.Path(__file__).parent / "vix_alloc.py").read_text(); exec(compile(src.split("B = {}")[0], "alloc", "exec"))
print("cagr/sharpe/drop: rule vs hold; p = share of random-date versions with Sharpe at least as good")
for px, dv in (("NDX", .007), ("GSPC", .018), ("RUT", .013)):
    q = load(px); q = q[(q.index >= "1990-02") & (q.index < "2026-12-28")]
    for lo, hi in (("1990", "2001"), ("2001", "2011-03-23"), ("2011-03-23", "2027")):
        s = q[(q.index >= lo) & (q.index < hi)]; ix = s.index; rf = load("IRX").reindex(ix).ffill().bfill().values / 25200; x = s.pct_change().fillna(0).values + dv / 252 - rf
        ent = entries(ix); xi = np.minimum(ix.searchsorted(ix[ent] + pd.Timedelta(days=28), side="right") - 1, len(ix) - 1); z = slots(ent, xi, 4); M = np.zeros((len(ent), len(ix)))
        for j, (i, e) in enumerate(zip(ent, xi)): M[j, i+1:e+1] = x[i+1:e+1]; M[j, i+1] -= 1e-4; M[j, e] -= 1e-4
        M *= z[:, None]; v = load("VIX").shift(1).reindex(ix).ffill().values[ent]; out = []
        for a, b in ((20, 25), (18, 25), (20, 28), (22, 27)):
            w = ~((v >= a) & (v <= b)); r = met(w @ M, rf)[0]; P = np.stack([np.roll(w, o) for o in range(8, len(w) - 8, 2)]); ps = met(P @ M, rf)[:, 1]; out.append(f"skip {a}-{b}: %.1f/%.2f/%.0f p%.2f" % (*r, (ps >= r[1]).mean()))
        print(px, lo, "hold %.1f/%.2f/%.0f" % tuple(met(M.sum(0), rf)[0]), "|", " | ".join(out))
