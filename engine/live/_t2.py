import sys, numpy as np, pandas as pd
sys.path.insert(0, "engine/live")
from plan_live import nb_state
from engine.experiments.noise_band_perfect import frame
from engine.experiments.vwap_fade import bars1
b = bars1("QQQ"); F = frame(b)
B = b.rename(columns={"vol": "volume", "vw": "average"})
print({k: type(v).__name__ for k, v in F.items()})
for ds, ks in (("2026-05-01", (269, 329)), ("2026-11-04", (89, 149))):
    d = pd.Timestamp(ds)
    x = B[(B.index.date <= d.date()) & (B.index.date > (d - pd.Timedelta(days=35)).date())]
    print(ds, "bars today", (x.index.date == d.date()).sum())
    pos, acts, c, ub, vw = nb_state(x, d.tz_localize("America/New_York") + pd.Timedelta(hours=16))
    i = F["C"].index.get_loc(d.date()) if d.date() in F["C"].index else F["C"].index.get_loc(d)
    for k in ks:
        print(" k", k, "mine c/ub/vw", round(c[k], 3), round(ub[k], 3), round(vw[k], 3),
              "| frame", {n: round(float(np.asarray(F[n])[i, k]), 3) for n in F if hasattr(F[n], "shape") and np.ndim(F[n]) == 2})
