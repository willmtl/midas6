# Sharpe 2 attempt 3: add the survivorship-corrected flagship small-cap book (daily, wheel_flag_mix_daily frame) as a third edge
import os, numpy as np, pandas as pd
from regime4 import rw, m, row, blend, R
from regime2 import MF

CSV = "/app/engine/.cache/flagship_daily.csv"
if os.path.exists(CSV):
    rf = pd.read_csv(CSV, index_col=0, parse_dates=True).iloc[:, 0]
else:
    src = open("/app/engine/experiments/wheel_flag_mix_daily.py").read()
    ns = {}
    exec(src[:src.index("    import dataclasses")], ns)   # flagship daily book only, stops before the wheel
    rf = ns["r0"]
    _tmp = str(CSV) + ".tmp"
    rf.to_csv(_tmp)
    os.replace(_tmp, CSV)

ix = rw.index
S = pd.DataFrame({"wheel": rw, "mix": m, "flag": rf.reindex(ix), "GLD": R.GLD.reindex(ix), "MF": MF.reindex(ix)}).fillna(0)
bil = R.BIL.reindex(ix).fillna(0)
print(S.corr().round(2).to_string())


def lev(r, x):   # fixed leverage x, borrowing at BIL
    return x * r - (x - 1) * bil


print("[2020-03+ | 2020-03..2023 | 2024+] CAGR% DD% Sharpe")
for c in ("mix", "wheel", "flag"):
    row(c, S[c])
W = {"wheel 80/flag 20": (.8, 0, .2, 0, 0), "wheel 70/mix 10/flag 20": (.7, .1, .2, 0, 0),
     "wheel 60/flag 20/GLD 20": (.6, 0, .2, .2, 0), "wheel 50/mix 10/flag 20/GLD 20": (.5, .1, .2, .2, 0),
     "wheel 50/flag 20/GLD 15/MF 15": (.5, 0, .2, .15, .15), "wheel 45/mix 10/flag 15/GLD 15/MF 15": (.45, .1, .15, .15, .15),
     "wheel 40/mix 15/flag 15/GLD 15/MF 15": (.4, .15, .15, .15, .15)}
for nm, w in W.items():
    b = blend([S[c] for c in S], np.array(w))
    row(nm, b)
    for x in (1.5, 2.0):
        row(f"  {x}x fixed", lev(b, x))
for cols in (["wheel", "flag", "GLD"], ["wheel", "mix", "flag", "GLD"], ["wheel", "mix", "flag", "GLD", "MF"]):
    iv = 1 / S[cols].rolling(63).std().shift(1)
    w = iv.div(iv.sum(axis=1), axis=0).fillna(1 / len(cols))
    b = (S[cols] * w).sum(axis=1)
    row("RP " + "+".join(cols), b)
    for x in (1.5, 2.0, 2.5):
        row(f"  {x}x fixed", lev(b, x))
