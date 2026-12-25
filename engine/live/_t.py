import sys, pandas as pd
sys.path.insert(0, "engine/live")
from plan_live import nb_state
from engine.experiments.noise_band_perfect import frame, run
from engine.experiments.vwap_fade import bars1
b = bars1("QQQ"); F = frame(b); log = []
run(F, freq=60, side="long", log=log)
days = F["C"].index
ref = {(days[i], k - 1, s) for i, k, s in log if k < F["nb"] and pd.Timestamp(days[i]) >= pd.Timestamp("2026-05-01")}
B = b.rename(columns={"vol": "volume", "vw": "average"})
got = set()
for d in pd.date_range("2026-05-01", "2026-11-30"):
    x = B[(B.index.date <= d.date()) & (B.index.date > (d - pd.Timedelta(days=35)).date())]
    st = nb_state(x, pd.Timestamp(d.date()).tz_localize("America/New_York") + pd.Timedelta(hours=16))
    if st is None: continue
    for a in st[1]:
        hh, mm = map(int, a[:5].split(":")); got.add((d.date(), hh * 60 + mm - 571, 1 if "BUY" in a else -1)) if "HOLD" not in a else got.update({(d.date(), hh * 60 + mm - 571, s) for s in (1, -1)})
print("ref", len(ref), "got", len(got), "missing", sorted(ref - got)[:5], "extra", sorted(got - ref)[:5])
