"""Round 3: threshold sensitivity and episode-by-episode check of the 'pause when VIX jumps' brake.
Usage: python vix_brake_check.py DATA_DIR unused   (same folder as vix_put_timing.py)"""
import numpy as np, pandas as pd, pathlib
src = (pathlib.Path(__file__).parent / "vix_put_timing.py").read_text().split("pd.set_option")[0]
g = {"__name__": "x"}; exec(compile(src, "timing", "exec"), g)
df, ladder, b, v, m20, regime = [g[k] for k in "df ladder b v m20 regime".split()]
d0 = df.dropna(subset=["VXN", "IRX"])
def eq(s):
    d = d0.assign(s=s).dropna(subset=["s"]); ent, M = ladder(d); w = d.s.values[ent]; rf = d.IRX.values / 25200
    f = lambda u: pd.Series(u @ M / 4 + rf, d.index); return f(w), f(np.ones(len(w))), f(np.full(len(w), w.mean())), w.mean()
dd = lambda x: 100 * ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min()
cg = lambda x: 100 * ((1 + x).prod()**(252 / len(x)) - 1)
for t in (1.05, 1.10, 1.15, 1.20, 1.30):
    x, a, m, e = eq(b(~((v > t * m20) & (v > 15)), m20)); print(f"pause if VIX>{t}x20d avg: exposure {e:.2f} cagr {cg(x):.1f} dd {dd(x):.1f} | same exposure all the time cagr {cg(m):.1f} dd {dd(m):.1f}")
x, a, m, e = eq(b(regime != "spiking", m20))
print("\nworst drawdown inside each period: brake / always / matched")
for lo, hi in [("2001", "2004"), ("2007-07", "2009-12"), ("2010", "2012"), ("2015", "2016"), ("2018", "2019-03"), ("2020", "2020-12"), ("2021-10", "2022-12"), ("2025", "2025-12"), ("2026", "2026-12")]:
    print(lo, hi, *[round(dd(z[lo:hi]), 1) for z in (x, a, m)])
z = (df.index >= "2026-12-01"); print("\nVIX/20d avg now", round((v / m20).iloc[-1], 2), "20d avg", round(m20.iloc[-1], 2))
