"""Beat-and-drop (video 2xHsRbm_xiQ: 13,098 US events over 25 years where a stock beat EPS estimates yet fell >= 5%; the sell-off
keeps going, about -0.7% excess at 3 months, t -4, under half outperform at every window). Our data is survivor-tilted (EODHD
earnings + cached bars, ~6k tickers, some delisted), so absolute drift is suspect (pead.py); the test is RELATIVE within the same
pool: beat & 2-day reaction <= -5% vs beat & reaction >= 0, miss & <= -5%, and all events. Reaction = close(R+1) / close(R-1) - 1
(covers before / after-market reports); forward excess vs SPY from close(R+1) over 5 / 20 / 60 sessions; price >= $5. Read from the
cache only (no fetch). Per era, mean / median / share > 0 / t.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/beat_drop.py"""
import glob
import os
import numpy as np
import pandas as pd

ERAS = (("all", "2000", "2026"), ("00-13", "2000", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))
H = (5, 20, 60)


def latest(pat):
    f = sorted(glob.glob(pat), key=os.path.getsize)
    return pd.read_parquet(f[-1]) if f else None


spy = latest("engine/.cache/bars/SPY_*").adj_close
rows = []
for ef in sorted({f.rsplit("_eps_", 1)[0] for f in glob.glob("engine/.cache/earnings/*_eps_*.parquet")}):
    tk = os.path.basename(ef)
    e, b = latest(ef + "_eps_*.parquet"), latest(f"engine/.cache/bars/{tk}_*.parquet")
    if b is None or len(b) < 300 or e is None:
        continue
    e = e.dropna(subset=["surprise_pct"])
    c = b.adj_close.dropna()
    c = c[~c.index.duplicated()]
    ex = c.pct_change().sub(spy.reindex(c.index).pct_change(), fill_value=np.nan)
    idx = c.index
    for d, s in zip(pd.to_datetime(e.report_date), e.surprise_pct):
        i = idx.searchsorted(d)
        if i < 1 or i + 1 + max(H) >= len(idx) or b.close.iloc[i] < 5 or (idx[i] - d).days > 4:
            continue
        rx = c.iloc[i + 1] / c.iloc[i - 1] - 1
        fw = [(1 + ex.iloc[i + 2:i + 2 + h]).prod() - 1 for h in H]
        rows.append((idx[i], tk, s, rx, *fw))
ev = pd.DataFrame(rows, columns=["d", "tk", "surp", "rx", *[f"f{h}" for h in H]]).set_index("d").sort_index()
ev = ev[(ev.rx.abs() < 1) & ev[[f"f{h}" for h in H]].abs().lt(3).all(axis=1)]
groups = {"beat & drop <= -5%": (ev.surp > 0) & (ev.rx <= -.05), "beat & up >= 0": (ev.surp > 0) & (ev.rx >= 0),
          "miss & drop <= -5%": (ev.surp < 0) & (ev.rx <= -.05), "all events": ev.surp.notna()}
out = [__doc__.splitlines()[0], f"events {len(ev)}, tickers {ev.tk.nunique()}", ""]
for g, m in groups.items():
    out.append(g)
    for name, a, z in ERAS:
        x = ev[m][a:z]
        out.append(f"  {name:6s} n {len(x):6d} " + "  ".join(
            f"{h}d {x[f'f{h}'].mean() * 100:+5.2f}% med {x[f'f{h}'].median() * 100:+5.2f}% up {(x[f'f{h}'] > 0).mean():3.0%} "
            f"t {x[f'f{h}'].mean() / x[f'f{h}'].std() * np.sqrt(len(x)):+5.1f}" for h in H))
    out.append("")
open("engine/reports/beat_drop.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
