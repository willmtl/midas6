# Sharpe 2 attempt 2: wheel + mix + diversifiers (GLD, managed futures, TLT), fixed and risk-parity weights, levered at BIL cost
import numpy as np, pandas as pd
from regime4 import rw, m, row, blend, R
from regime2 import MF

ix = rw.index
S = pd.DataFrame({"wheel": rw, "mix": m, "GLD": R.GLD.reindex(ix), "TLT": R.TLT.reindex(ix), "MF": MF.reindex(ix)}).fillna(0)
bil = R.BIL.reindex(ix).fillna(0)
print(S.corr().round(2).to_string())


def lev(r, tv, cap=2.0, look=21):
    L = (tv / (r.rolling(look).std().shift(1) * np.sqrt(252))).clip(upper=cap).fillna(1)
    return L * r - (L - 1).clip(lower=0) * bil - L.diff().abs().fillna(0) * .001


print("[2020-03+ | 2020-03..2023 | 2024+] CAGR% DD% Sharpe")
row("mix PIT10+POC", m)
row("wheel", S.wheel)
for w in ((.8, 0, .2, 0, 0), (.7, .1, .2, 0, 0), (.7, 0, .2, 0, .1), (.6, .1, .2, 0, .1), (.6, .1, .15, .05, .1), (.5, .1, .2, .1, .1), (.6, 0, .2, 0, .2)):
    b = blend([S[c] for c in S], np.array(w))
    nm = "/".join(f"{c} {int(x * 100)}" for c, x in zip(S, w) if x)
    row(nm, b)
    for tv in (.15, .20, .25):
        row(f"  lev {int(tv * 100)}% vol (max 2x)", lev(b, tv))
for cols in (["wheel", "GLD"], ["wheel", "GLD", "MF"], ["wheel", "mix", "GLD"], ["wheel", "mix", "GLD", "MF"], ["wheel", "GLD", "TLT", "MF"]):
    iv = 1 / S[cols].rolling(63).std().shift(1)
    w = iv.div(iv.sum(axis=1), axis=0).fillna(1 / len(cols))
    b = (S[cols] * w).sum(axis=1)
    row("RP " + "+".join(cols), b)
    for tv in (.15, .20, .25):
        row(f"  lev {int(tv * 100)}% vol (max 2x)", lev(b, tv))
