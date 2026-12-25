"""Big buyback authorization day trade split by whether the announcement came with earnings (goal: make the trade better).
Rows: buyback_authsize_intraday_rows.csv (open-to-close vs SPY, 10 bp, size >= 5%, $1B+). With earnings = an EODHD report date
within 3 calendar days before/after the filing date (latest cached earnings parquet per ticker); no file = unknown.
  deck-stack exec backend -- python -m engine.experiments.buyback_authsize_earn"""
import glob
import numpy as np, pandas as pd
import engine.data as D

R = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_intraday_rows.csv", parse_dates=["filed"])
lab = []
for t, f in zip(R.t, R.filed):
    fs = sorted(glob.glob(str(D.ROOT / "earnings" / f"{t}_eps_*.parquet")))
    if not fs:
        lab.append("unknown"); continue
    d = pd.to_datetime(pd.read_parquet(fs[-1]).report_date)
    lab.append("with earnings" if ((d - f).dt.days.abs() <= 3).any() else "standalone")
R["earn"] = lab
c = "09:30-15:55"
for per, m in (("IS <=2020", R.filed <= "2020-12-31"), ("OOS 2021+", R.filed > "2020-12-31")):
    for g in ("with earnings", "standalone", "unknown"):
        v = R.loc[m & (R.earn == g), c].dropna()
        if len(v) < 10:
            print(f"  {per} {g:13s} n {len(v)}"); continue
        k = v.drop(v.nlargest(len(v) // 20).index)
        print(f"  {per} {g:13s} n {len(v):4d} mean {v.mean():+.2%} med {v.median():+.2%} hit {(v > 0).mean():.0%} t {v.mean() / v.std() * len(v) ** .5:+.1f} | no top5% {k.mean():+.2%}")
R.to_csv(D.ROOT.parent / "reports/buyback_authsize_intraday_rows.csv", index=False)

# control: every earnings reaction session (window_events.csv from backend/buyback_window.py), open -> close vs SPY, $1B+, 10 bp
W = pd.read_csv(D.ROOT / "backend/bb/window_events.csv", parse_dates=["report_date"])
W = W[W.mcap >= 1e9]
C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet")
W["day"] = C.index[W.r.astype(int)]
out = []
for d, g in W.groupby("day"):
    f = D.ROOT / "grouped" / f"{d.date()}.parquet"
    try: q = pd.read_parquet(f, columns=["ticker", "open", "close"]).set_index("ticker")
    except Exception: continue
    if "SPY" not in q.index: continue
    s = q.close["SPY"] / q.open["SPY"]
    g = g[g.t.isin(q.index)]
    out.append(pd.DataFrame({"report_date": g.report_date, "pbq": g.pbq, "oc": q.close[g.t].values / q.open[g.t].values - s - .001}))
O = pd.concat(out)
O = O[O.oc.abs() < .5]
print("\ncontrol: all earnings reaction sessions, $1B+, open -> close vs SPY, 10 bp")
for per, m in (("IS <=2020", O.report_date <= "2020-12-31"), ("OOS 2021+", O.report_date > "2020-12-31")):
    for gn, gm in (("all", O.oc == O.oc), ("buyback cash top quintile", O.pbq == 5)):
        v = O.loc[m & gm, "oc"]
        print(f"  {per} {gn:26s} n {len(v):5d} mean {v.mean():+.2%} med {v.median():+.2%} hit {(v > 0).mean():.0%}")
