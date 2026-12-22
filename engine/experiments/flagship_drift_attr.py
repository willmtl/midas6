"""Which retained flagship picks make up the drifted-vs-target gap (same-exposure drift rule): (target w - drifted w) x month return."""
import json
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
q["wd"] = q.w
prev, pe = {}, None
for dt in sorted(q.date.unique()):
    g = q[q.date == dt]
    same = g.expo.iloc[0] == pe
    pe = g.expo.iloc[0]
    drift = {r.ticker: (prev[r.ticker] if same else r.w) for r in g.itertuples() if r.ticker in prev}
    sd = sum(drift.values())
    if sd > pe:
        drift = {k: v * pe / sd for k, v in drift.items()}
    free = max(pe - sum(drift.values()), 0)
    new = g[~g.ticker.isin(drift)]
    for i, r in g.iterrows():
        q.loc[i, "wd"] = drift[r.ticker] if r.ticker in drift else (r.w / new.w.sum() * free if len(new) and new.w.sum() > 0 else 0)
    h = q[q.date == dt]; pr = (h.wd * h.ret).sum()   # return of the drifted book actually held
    prev = {r.ticker: q.loc[r.Index, "wd"] * (1 + r.ret) / (1 + pr) for r in h.itertuples()}
q["gap"] = (q.w - q.wd) * q.ret
q["year"] = pd.to_datetime(q.date).dt.year
print("gap (target minus drift, month return points) by year:")
print(q.groupby("year").gap.sum().round(4).to_string())
print("\nlargest 12 contributions 2020-2022:")
t = q[(q.year >= 2020) & (q.year <= 2022)].reindex(q.gap.abs().sort_values(ascending=False).index).dropna(subset=["gap"])
print(t[(t.year >= 2020) & (t.year <= 2022)].head(12)[["date", "ticker", "w", "wd", "ret", "gap"]].round(3).to_string(index=False))
top = t.head(5).gap.sum()
print(f"\n2020-2022 total gap {t.gap.sum():.3f}, top 5 {top:.3f}")
