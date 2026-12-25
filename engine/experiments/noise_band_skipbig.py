"""Noise-band momentum: skip the day after a big QQQ move (follow-up to noise_band_topdays.md, 2026-12-24).
Hindsight warning: this bucket was spotted after both periods had been seen, so 2024+ is not a clean out-of-sample here;
the clean test is the live sample from 2026-12-24 (noise_band_paper.py).
Rule: paper rules, hourly checks, 0.3 bp a side. Big move = prior day |close-to-close| above an IS 2020-23 quantile (70/80/90/95%),
measured two ways: in today's band units (as noise_band_topdays) and as a z-score on the 60-day daily std.
Also: what the skipped days earn (tails), a placebo (skip as many random days, 1000x), SPY and IWM.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/noise_band_skipbig.py > engine/reports/noise_band_skipbig.txt"""
import numpy as np
import pandas as pd
from engine.experiments.noise_band_perfect import frame, run
from engine.experiments.vwap_fade import bars1

IS, OOS = slice("2020", "2023"), slice("2024", None)
sh = lambda x: x.mean() / x.std() * 252 ** .5 if len(x) > 20 and x.std() > 0 else np.nan
wo5 = lambda x: x.sort_values().iloc[:-5].sum() * 100 if len(x) > 5 else np.nan
rng = np.random.default_rng(0)

for tk in ("QQQ", "SPY", "IWM"):
    F = frame(bars1(tk))
    r = run(F, freq=60, cost=.3e-4)
    C, O, pc = (F[k].copy() for k in ("C", "O", "pc"))
    C.index = O.index = pc.index = pd.to_datetime(C.index)
    mv = (C[389] / pc - 1).abs().shift(1)                            # prior day's |close-to-close|
    sig = (C.div(O, axis=0) - 1).abs().rolling(14).mean().shift(1)[29]
    feats = {"band units": (mv / sig).reindex(r.index), "60d z": (mv / np.log(C[389]).diff().rolling(60).std().shift(1)).reindex(r.index)}
    print(f"\n==== {tk}: no filter all {sh(r):.2f} | IS {sh(r[IS]):.2f} | OOS {sh(r[OOS]):.2f}; OOS without top 5 {wo5(r[OOS]):.1f}%")
    for fn, x in feats.items():
        for q in (.7, .8, .9, .95):
            cut = x[IS].quantile(q)
            skip = (x > cut).values
            k = r[~skip]
            s = r[skip]
            line = (f"{fn:10s} skip top {100 - q * 100:.0f}% (cut {cut:.2f}): days skipped {skip.mean():.2f} | Sharpe all {sh(k):.2f} IS {sh(k[IS]):.2f} OOS {sh(k[OOS]):.2f} "
                    f"| OOS without top 5 {wo5(k[OOS]):.1f}% | skipped days: n {len(s)} mean {s.mean() * 1e4:.1f} bp, IS {s[IS].mean() * 1e4:.1f}, OOS {s[OOS].mean() * 1e4:.1f}, "
                    f"without their worst 5 {-wo5(-s):.1f}%, best 5 {s.nlargest(5).sum() * 100:.1f}%")
            if tk == "QQQ" and fn == "band units":
                gain = sh(k) - sh(r)
                pl = [sh(r[~rng.permutation(skip)]) - sh(r) for _ in range(1000)]
                line += f" | placebo p {np.mean(np.array(pl) >= gain):.3f}"
                if q == .8:
                    m = (r.where(~skip, 0) - r).resample("ME").sum()
                    for nm, mm in (("all", m), ("IS", m[IS]), ("OOS", m[OOS])):
                        srt = mm.sort_values()
                        line += (f"\n    monthly gain (pp) {nm}: n {len(mm)} sum {mm.sum() * 100:.1f} pos {(mm > 0).mean():.2f} "
                                 f"without top 5 {srt.iloc[:-5].sum() * 100:.1f} without top 10% {srt.iloc[:-max(1, len(mm) // 10)].sum() * 100:.1f}")
                    line += "\n    by year Sharpe no filter -> skip: " + str({y: (round(sh(r[str(y)]), 2), round(sh(k[str(y)]), 2)) for y in range(2020, 2027)})
            print(line)

# Is it just volatility timing? Skipped days held flat (0) instead of dropped, vs the paper's vol-target sizing, QQQ.
from engine.experiments.noise_band_perfect import vt
F = frame(bars1("QQQ"))
r = run(F, freq=60, cost=.3e-4)
C, O, pc = (F[k].copy() for k in ("C", "O", "pc"))
C.index = O.index = pc.index = pd.to_datetime(C.index)
x = ((C[389] / pc - 1).abs().shift(1) / (C.div(O, axis=0) - 1).abs().rolling(14).mean().shift(1)[29]).reindex(r.index)
print("\n==== QQQ, skipped days flat (0), and vs vol-target sizing (2% daily vol target, max 4x) ====")
v = vt(r, F)
for q in (.7, .8, .9):
    keep = (x <= x[IS].quantile(q)) | x.isna()
    for nm, y in ((f"1x, skip top {100 - q * 100:.0f}% flat", r.where(keep, 0)), (f"vol target, skip top {100 - q * 100:.0f}% flat", v.where(keep, 0))):
        print(f"{nm:32s} Sharpe all {sh(y):.2f} IS {sh(y[IS]):.2f} OOS {sh(y[OOS]):.2f} | sum {y.sum() * 100:.1f}% OOS {y[OOS].sum() * 100:.1f}% "
              f"without top 5 {wo5(y[OOS]):.1f}% | worst day {y.min() * 100:.2f}%")
for nm, y in (("1x, no filter", r), ("vol target, no filter", v)):
    print(f"{nm:32s} Sharpe all {sh(y):.2f} IS {sh(y[IS]):.2f} OOS {sh(y[OOS]):.2f} | sum {y.sum() * 100:.1f}% OOS {y[OOS].sum() * 100:.1f}% "
          f"without top 5 {wo5(y[OOS]):.1f}% | worst day {y.min() * 100:.2f}%")
print(f"corr of skip flag with 14-day vol rank: {(x > x[IS].quantile(.8)).astype(float).corr(F['bh'].rolling(14).std().shift(1).set_axis(pd.to_datetime(F['bh'].index)).reindex(r.index).rank()):.2f}")
