"""Noise-band momentum: can its best days be spotted in advance? (follow-up to noise_band_paper.md, 2026-12-24)
Rule: paper rules with hourly checks at 0.3 bp a side (the real IBKR quote cost). Polygon QQQ 1m bars 2020-2026-11.
Features known by the first check (10:00): overnight gap and first-30-min move in band units, band width vs its 1-year median,
prior VIX close, 5-day vs 60-day realized vol, prior day's rule return, scheduled FOMC / CPI / payrolls day, weekday.
1. The top 10 days with their features.  2. Each feature in quintiles (cut on IS 2020-23): mean, share of the top-10% days,
sum without the top 5 days, IS vs OOS 2024+.  3. Trade only when a feature is in its top or bottom 2 quintiles (IS cut): IS-best
of the 2 x 8 filters, OOS read once, tails.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/noise_band_topdays.py > engine/reports/noise_band_topdays.txt"""
import numpy as np
import pandas as pd
from engine import data
from engine.diary import FOMC, CPI, NFP
from engine.experiments.noise_band_perfect import frame, run
from engine.experiments.vwap_fade import bars1

F = frame(bars1("QQQ"))
r = run(F, freq=60, cost=.3e-4)
C, O, pc = F["C"], F["O"], F["pc"]
C.index = O.index = pc.index = pd.to_datetime(C.index)
sig = (C.div(O, axis=0) - 1).abs().rolling(14).mean().shift(1)[29]  # band half-width at the 10:00 check
cl = C[389]
rv = lambda n: np.log(cl).diff().rolling(n).std()
vix = data.fred("VIXCLS")
vix = vix.iloc[:, 0] if isinstance(vix, pd.DataFrame) else vix
X = pd.DataFrame({
    "gap in bands": (O / pc - 1).abs() / sig,
    "10:00 move in bands": (C[29] / O - 1).abs() / sig,
    "band vs 1y median": sig / sig.rolling(250).median(),
    "prior VIX": vix.reindex(C.index.union(vix.index)).ffill().shift(1).reindex(C.index),
    "rv5 / rv60": (rv(5) / rv(60)).shift(1),
    "prior day rule return": r.reindex(C.index).shift(1),
    "prior day |QQQ| in bands": (cl / pc - 1).abs().shift(1) / sig,
}).reindex(r.index)
X["event day"] = r.index.isin(FOMC.union(CPI).union(NFP)).astype(float)
X["weekday"] = r.index.dayofweek.astype(float)
IS, OOS = slice("2020", "2023"), slice("2024", None)
top = r >= r.quantile(.9)
sh = lambda x: x.mean() / x.std() * 252 ** .5 if len(x) > 20 and x.std() > 0 else np.nan
wo5 = lambda x: x.sort_values().iloc[:-5].sum() * 100 if len(x) > 5 else np.nan
pd.set_option("display.width", 250)

print(f"rule at 0.3 bp: all {sh(r):.2f} | IS {sh(r[IS]):.2f} | OOS {sh(r[OOS]):.2f}; sum {r.sum() * 100:.1f}%, without top 5 {wo5(r):.1f}%, "
      f"without top 10% {r[~top].sum() * 100:.1f}%; top-10% days hold {r[top].sum() / r.sum() * 100:.0f}% of the sum")
print("\n== 1. top 10 days ==")
print(pd.concat([r.rename("ret %") * 100, X], axis=1).loc[r.nlargest(10).index].round(2).to_string())
print("\nfeature medians: top-10% days vs the rest")
print(pd.DataFrame({"top 10%": X[top].median(), "rest": X[~top].median(), "top 10% IS": X[IS][top[IS]].median(),
                    "top 10% OOS": X[OOS][top[OOS]].median()}).round(2).to_string())

print("\n== 2. quintiles (cut on IS); per bucket: n, mean bp, share of top-10% days, sum %, sum without top 5 % ==")
for f in X:
    if f in ("event day", "weekday"):
        q = X[f]
    else:
        edges = np.unique(X[f][IS].quantile([0, .2, .4, .6, .8, 1]).values)
        q = pd.Series(np.digitize(X[f], edges[1:-1]), r.index).where(X[f].notna())
    out = []
    for b in sorted(q.dropna().unique()):
        for nm, p in (("IS", IS), ("OOS", OOS)):
            x = r[p][q[p] == b]
            out.append(dict(bucket=int(b), period=nm, n=len(x), bp=round(x.mean() * 1e4, 1), top_share=round(top[p][q[p] == b].mean(), 2),
                            sum=round(x.sum() * 100, 1), wo5=round(wo5(x), 1)))
    print(f"\n-- {f}")
    print(pd.DataFrame(out).pivot(index="bucket", columns="period").to_string())

print("\n== 3. trade only in the top / bottom 2 quintiles of one feature (IS cut), 14 filters ==")
res = []
for f in X.columns.drop(["event day", "weekday"]):
    lo, hi = X[f][IS].quantile([.4, .6])
    for side, m in (("top 40%", X[f] >= hi), ("bottom 40%", X[f] <= lo)):
        x = r.where(m, 0.)
        res.append(dict(filter=f"{f} {side}", days_traded=round(m.mean(), 2), IS=round(sh(x[IS]), 2), OOS=round(sh(x[OOS]), 2),
                        IS_wo5=round(wo5(x[IS]), 1), OOS_wo5=round(wo5(x[OOS]), 1), OOS_sum=round(x[OOS].sum() * 100, 1)))
for nm, m in (("event days only", X["event day"] == 1), ("non-event days", X["event day"] == 0)):
    x = r.where(m, 0.)
    res.append(dict(filter=nm, days_traded=round(m.mean(), 2), IS=round(sh(x[IS]), 2), OOS=round(sh(x[OOS]), 2),
                    IS_wo5=round(wo5(x[IS]), 1), OOS_wo5=round(wo5(x[OOS]), 1), OOS_sum=round(x[OOS].sum() * 100, 1)))
res.append(dict(filter="no filter", days_traded=1., IS=round(sh(r[IS]), 2), OOS=round(sh(r[OOS]), 2), IS_wo5=round(wo5(r[IS]), 1),
                OOS_wo5=round(wo5(r[OOS]), 1), OOS_sum=round(r[OOS].sum() * 100, 1)))
print(pd.DataFrame(res).sort_values("IS", ascending=False).to_string(index=False))
