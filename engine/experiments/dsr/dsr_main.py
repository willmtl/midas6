"""Deflated Sharpe (Bailey & Lopez de Prado 2014) of the adopted main strategy (overlays x0.5 after VIX/VIX3M > 1.05,
weights W1) and the plain stack, at several trial counts N. Null variance of trial Sharpes = 1/T (trials are pure noise);
1191 = '## ' entries in RESEARCH_LOG.md, a floor on whole-repo trials. Reuses bills_fix_rescore.py setup (daily excess e).
Usage: python -W ignore -m engine.experiments.dsr.dsr_main > engine/reports/dsr_main.txt"""
src = open('engine/experiments/swing_wheel/bills_fix_rescore.py').read()
exec(src[src.index("src = open"):src.index('def line')])
from engine.metrics import dsr
NS = (1, 10, 100, 1191, 10000)


def drow(lbl, e):
    for part, m in (("full", slice(None)), ("IS 2020-23", IS), ("OOS 2024+", ~IS)):
        x = e[m]; z = (x - x.mean()) / x.std()
        print(f"{lbl:20s} {part:10s} T {len(x):4d} Sh {sha(x):4.2f} skew {(z ** 3).mean():5.2f} kurt {(z ** 4).mean():5.1f} | " +
              " ".join(f"N{N}: hurdle {h * 252 ** .5:4.2f} DSR {p:.3f}" for N in NS for h, p in [dsr(x, N)]))


if __name__ == '__main__':
    for lbl, e in (("main (adopted)", evp(W1, Gv, mult)), ("plain main mix W0", evp(W0, Gv)), ("stack only (G)", Gv[:, 0] if Gv.ndim > 1 else Gv)):
        drow(lbl, e)
