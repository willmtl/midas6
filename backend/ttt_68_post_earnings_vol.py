"""Item 68, post-earnings volatility forecast recovery (stock level; the implied-vol part needs chains). For EODHD earnings
events (PIT top 500, live, known stamp, 2020+), compare volatility estimates that include the reaction day with the same
estimate with the reaction-day return removed, k sessions after the event: close-to-close 20- and 60-session realized vol
and an EWMA (lambda 0.94, RiskMetrics). Distortion = with / without - 1 (median and p90 across events) by k. Also the
accuracy question: does the jump-inflated estimate over-forecast the next 20 sessions' realized vol (ratio forecast /
realized, with vs without the jump)."""
import numpy as np, pandas as pd, ttt_common as C, ttt_earn_common as EC

P = C.panel()
E = EC.events(P); E = E[(E.d >= C.IS[0]) & (E.d <= "2026-09-30")].copy()
R = P["ret"].values; col = {t: k for k, t in enumerate(P["cf"].columns)}
E = E.sample(min(len(E), 6000), random_state=0)
ks = [0, 1, 5, 10, 15, 19, 20, 21, 30, 40, 59, 60, 61]
out = {k: {"rv20": [], "rv60": [], "ewma": []} for k in ks}; fc = []
for t, b in zip(E.t.values, E.i.values):
    r = R[:, col[t]]
    seg = r[b - 70: b + 85]
    if len(seg) < 155 or np.isnan(seg).mean() > .05: continue
    seg = np.nan_to_num(seg); j = 70                                     # reaction-day return at index j
    clean = seg.copy(); clean[j] = 0.0
    lam = .94; v = np.full(len(seg), np.nan); vc = v.copy(); v[0] = vc[0] = seg[:20].var()
    for i in range(1, len(seg)):
        v[i] = lam * v[i - 1] + (1 - lam) * seg[i] ** 2; vc[i] = lam * vc[i - 1] + (1 - lam) * clean[i] ** 2
    for k in ks:
        i = j + k
        for w in (20, 60):
            a = seg[i - w + 1: i + 1]                                    # same estimator on the w-1 days without the jump
            out[k][f"rv{w}"].append(a.std() / np.delete(a, w - 1 - k).std() - 1 if k < w else 0.0)
        out[k]["ewma"].append(np.sqrt(v[i] / vc[i]) - 1)
    real = seg[j + 1: j + 21].std()
    fc.append((seg[j - 19: j + 1].std() / real, clean[j - 19: j + 1][np.arange(20) != 19].std() / real))
rows = []
for k in ks:
    rows.append(dict(k=k, **{f"{m} med %": 100 * np.median(out[k][m]) for m in out[k]}, **{f"{m} p90 %": 100 * np.percentile(out[k][m], 90) for m in out[k]}))
T = pd.DataFrame(rows).set_index("k").round(1)
f = np.array(fc)
body = (f"Events {len(f)} (random sample of up to 6000).\n\n## Distortion of the estimate k sessions after the reaction day (with jump / without - 1)\n\n```\n" +
        T.to_string() + "\n```\n\n## Forecast of next-20-session realized vol at the reaction close (ratio forecast / realized)\n\n" +
        f"20-session vol including the jump: median {np.median(f[:, 0]):.2f}, p90 {np.percentile(f[:, 0], 90):.2f}; excluding it: median {np.median(f[:, 1]):.2f}, p90 {np.percentile(f[:, 1], 90):.2f}.\n")
C.write("ttt_68_post_earnings_vol", __doc__, body)
