"""Big buyback authorization day trade, intraday path (goal: make the trade better). Events as buyback_authsize_options.py
(authorization >= 5% of market cap, market cap >= $1B), trade session = session after the filing session. Polygon 5-minute
bars (raw) for the stock and SPY. Variants, all vs SPY over the same window, 10 bp round trip:
entry at the 09:30 open / 09:45 / 10:00 bar open; exit at the 09:30 / 09:35 / 09:40 / 09:55 / 10:30 / 12:00 / 14:00 / 15:55 bar close;
stop: exit at entry x (1 - s) the first bar whose low touches it (s 1/2/3%), else at the close.
  deck-stack exec backend -- timeout 3000 python -u -m engine.experiments.buyback_authsize_intraday"""
import numpy as np, pandas as pd
import engine.data as D

E = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", parse_dates=["filed"])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].copy()
C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet")
pos = C.index.searchsorted(E.filed) + 1
E = E[pos < len(C)].assign(td=C.index[pos[pos < len(C)]])
rows = []
for x in E.itertuples():
    d = str(x.td.date())
    try:
        b, s = D.bars_5m(x.ticker, d), D.bars_5m("SPY", d)
    except Exception as e:
        print(x.ticker, d, "err", str(e)[:80], flush=True); continue
    if len(b) < 70 or len(s) < 70:
        continue
    b.index, s.index = b.index.strftime("%H:%M"), s.index.strftime("%H:%M")
    r = dict(t=x.ticker, filed=x.filed, gap=x.gap)
    for en in ("09:30", "09:45", "10:00"):
        if en not in b.index or en not in s.index:
            continue
        p0, q0 = b.open[en], s.open[en]
        for ex in ("09:30", "09:35", "09:40", "09:55", "10:30", "12:00", "14:00", "15:55"):
            if ex in b.index and ex in s.index:
                r[f"{en}-{ex}"] = b.close[ex] / p0 - s.close[ex] / q0 - .001
        if en == "09:30" and "15:55" in b.index:
            after = b.loc[en:]
            for st in (.01, .02, .03):
                hit = after.index[after.low <= p0 * (1 - st)]
                ex = hit[0] if len(hit) else "15:55"
                px = p0 * (1 - st) if len(hit) else b.close["15:55"]
                r[f"stop {st:.0%}"] = px / p0 - s.close[ex] / q0 - .001
    rows.append(r)
R = pd.DataFrame(rows)
R.to_csv(D.ROOT.parent / "reports/buyback_authsize_intraday_rows.csv", index=False)
print("events with bars", len(R))
for per, m in (("IS <=2020", R.filed <= "2020-12-31"), ("OOS 2021+", R.filed > "2020-12-31")):
    print(f"\n== {per} ==")
    for c in [c for c in R.columns if "-" in c or c.startswith("stop")]:
        v = R.loc[m, c].dropna(); k = v.drop(v.nlargest(len(v) // 20).index)
        print(f"  {c:12s} n {len(v):4d} mean {v.mean():+.2%} med {v.median():+.2%} sd {v.std():.2%} t {v.mean() / v.std() * len(v) ** .5:+.1f}"
              f" hit {(v > 0).mean():.0%} | no top5% {k.mean():+.2%} | worst5% avg {v.nsmallest(max(1, len(v) // 20)).mean():+.2%}")
