"""8-K buyback announcements split by follow-through (the 'completion history' idea in things_to_try #33).
Program-completion data is not on disk, so the track record is the share count actually retired before the
announcement: the point-in-time panel row (backend _bb/buyback_panel.csv, latest formation date before the filing:
ns = YoY split-adjusted share change, pb = buyback cash last CY / mcap). Proven buyer: ns < -2%; talker: ns >= 0.
Same events and book as buyback_8k (activist_13d.run: buy the next open, 6 cells, 2017-2020 ranks, 2021+ checks).
  deck-stack exec backend -- python -m engine.experiments.buyback_followthrough"""
import pandas as pd
from engine import data
from engine.experiments import activist_13d
from engine.experiments.buyback_8k import Q, month

ms = [str(p) for p in pd.period_range("2016-10", pd.Timestamp.today().to_period("M") - 1, freq="M")]
f = pd.concat([month(m, q) for q in Q for m in ms])
f["ticker"] = f.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
f = f.dropna().assign(filed=lambda x: pd.to_datetime(x.filed)).sort_values("filed")
keep, last = [], {}
for tk, d in zip(f.ticker, f.filed):
    ok = tk not in last or (d - last[tk]).days > 90
    keep.append(ok)
    last[tk] = d if ok else last[tk]
e = f[keep][["ticker", "filed"]].astype({"filed": "datetime64[ns]"})

pn = pd.read_csv(data.ROOT / "backend/bb/buyback_panel.csv", parse_dates=["fd"])[["t", "fd", "ns", "pb"]]
pn = pn.rename(columns={"t": "ticker"}).astype({"fd": "datetime64[ns]"}).sort_values("fd")
e = pd.merge_asof(e.sort_values("filed"), pn, left_on="filed", right_on="fd", by="ticker", allow_exact_matches=False)
e = e.dropna(subset=["ns"])
print(f"{len(e)} announcements with a panel row")
for lab, m in (("proven buyer ns < -2%", e.ns < -.02), ("talker ns >= 0", e.ns >= 0),
               ("proven + heavy cash (pb >= 3%)", (e.ns < -.02) & (e.pb >= .03))):
    print(f"\n===== {lab} =====")
    activist_13d.run(e[m][["ticker", "filed"]].copy(), lab, 0, 1, "2020-12-31")

# opportunistic: announced after the stock fell (63-session return before the filing, grouped closes from buyback_window.py)
C = pd.read_parquet(data.ROOT / "backend/bb/grouped_close.parquet")
pos = C.index.searchsorted(e.filed) - 1
e["dd"] = [C[t].iloc[p] / C[t].iloc[p - 63] - 1 if t in C and p >= 63 else float("nan") for t, p in zip(e.ticker, pos)]
for lab, m in (("announced after a 63-session fall > 15%", e.dd < -.15), ("announced after a 63-session rise > 15%", e.dd > .15)):
    print(f"\n===== {lab} =====")
    activist_13d.run(e[m][["ticker", "filed"]].copy(), lab, 0, 1, "2020-12-31")
