"""Round 5: why do weekly-ladder (model) and monthly (real) results disagree, and is 'close early' bad only because of costs?
Usage: python vix_brake_why.py DATA_DIR"""
import sys, numpy as np, pandas as pd, pathlib
src = (pathlib.Path(__file__).parent / "vix_brake_oos.py").read_text().split("J = [")[0]
exec(compile(src, "oos", "exec"))
END = "2026-12-28"
print("switches/yr", {k: round(feats(V.index)[k].diff().abs().sum() / (len(V) / 252), 1) for k in ("go", "strict")})
for nm in ("PUT", "QYLD", "QQQladder"):
    for rule in ("go", "strict"):
        for c in (0, .0005, .001):
            z = daily("x", nm, "1996", END, rule, cost=c); print(f"close early {nm:9} {rule:6} cost {c:.2%}: cagr {z['cagr']:.1f} (always {z['always']:.1f}, matched {z['matched']:.1f}) dd {z['dd']:.0f} (matched {z['matched_dd']:.0f}) tail {z['tail']:.1f} ({z['matched_tail']:.1f}) p_sh {z['p_sh']:.2f} p_tail {z['p_tail']:.2f}")
z = daily("x", "PUT", "1996", END, "strict", monthly=True); print("REAL PUT monthly roll strict", {k: round(v, 2) for k, v in z.items() if k != "test"})
print("\nsame model, one put every 4 weeks, by which week you start (whole capital each time)")
for nm, px, iv, lo in (("S&P", "GSPC", "VIX", "1990"), ("QQQ", "QQQ", "VXN", "2001")):
    for dl in (.3, .5):
        q = load(px); d = pd.DataFrame({"q": q}); d["VXN"] = load(iv).reindex(d.index).ffill(limit=3); d["IRX"] = load("IRX").reindex(d.index).ffill(); d["s"] = feats(d.index).go
        d = d.dropna(); d = d[(d.index >= lo) & (d.index < END)]; ent, M = ladder(d, delta=dl); w = d.s.values[ent]; rf = d.IRX.values / 25200
        for k in range(4):
            a, c, m = [met(u[k::4] @ M[k::4], rf) for u in (w, np.ones_like(w), np.full_like(w, w[k::4].mean()))]
            print(f"{nm} d{dl} start {k}: brake cagr {a[3]:.1f} dd {a[1]:.0f} tail {a[2]:.1f} | matched {m[3]:.1f} {m[1]:.0f} {m[2]:.1f}")
