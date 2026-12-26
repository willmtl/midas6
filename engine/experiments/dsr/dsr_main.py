"""Deflated Sharpe (Bailey & Lopez de Prado 2014) of the adopted main strategy (overlays x0.5 after VIX/VIX3M > 1.05,
weights W1) and the plain stack, at several trial counts N. Null variance of trial Sharpes = 1/T (trials are pure noise);
1191 = '## ' entries in RESEARCH_LOG.md, a floor on whole-repo trials. Reuses bills_fix_rescore.py setup (daily excess e).
Usage: python -W ignore -m engine.experiments.dsr.dsr_main > engine/reports/dsr_main.txt"""
src = open('engine/experiments/swing_wheel/bills_fix_rescore.py').read()
exec(src[src.index("src = open"):src.index('def line')])
from statistics import NormalDist
norm = NormalDist()
skew = lambda x: (((x - x.mean()) / x.std()) ** 3).mean()
kurtosis = lambda x, fisher=False: (((x - x.mean()) / x.std()) ** 4).mean()


def dsr(e, N):
    T = len(e); s = e.mean() / e.std(); g3 = skew(e); g4 = kurtosis(e, fisher=False)
    g = .5772156649
    s0 = (1 / T) ** .5 * ((1 - g) * norm.inv_cdf(1 - 1 / N) + g * norm.inv_cdf(1 - 1 / (N * np.e))) if N > 1 else 0.
    return s0 * 252 ** .5, norm.cdf((s - s0) * (T - 1) ** .5 / (1 - g3 * s + (g4 - 1) / 4 * s * s) ** .5)


rows = [("main (adopted)", evp(W1, Gv, mult)), ("plain main mix W0", evp(W0, Gv)), ("stack only (G)", Gv[:, 0] if Gv.ndim > 1 else Gv)]
for lbl, e in rows:
    for part, m in (("full", slice(None)), ("IS 2020-23", IS), ("OOS 2024+", ~IS)):
        x = e[m]
        print(f"{lbl:20s} {part:10s} T {len(x):4d} Sh {sha(x):4.2f} skew {skew(x):5.2f} kurt {kurtosis(x, fisher=False):5.1f} | " +
              " ".join(f"N{N}: hurdle {h:4.2f} DSR {p:.3f}" for N in (1, 10, 100, 1191, 10000) for h, p in [dsr(x, N)]))
