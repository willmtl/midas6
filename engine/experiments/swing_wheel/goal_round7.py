"""Goal round 7: robustness of round 6's pass, overlays x m while VIX / VIX3M > threshold (prior close). Round 6: x0.5 above 1.05 passed
the strict rule (69.2 / 2.99, OOS 57.4 / 2.84, bootstrap 68%) on 3% of days, but threshold 1.0 failed. Here: threshold 1.00..1.15 x
m 0 / 0.25 / 0.5 / 0.75, weights refit (main objective, bound 1, no margin); then for the round-6 pick, its gain over the main split by
gated episode (contiguous gated days + 10 sessions after), and the gain without its best episode.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round7.py > engine/reports/goal_round7.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in')])
print("\n== threshold x multiplier grid")
for th in (1.0, 1.02, 1.04, 1.05, 1.06, 1.08, 1.10, 1.15):
    print(f"-- ratio > {th:.2f}: {(ratio > th).mean():.1%} of days")
    for m in (0, .25, .5, .75): show(f"overlays x{m} while ratio > {th:.2f}", Gv, np.where(ratio > th, m, 1.)[:, None])

print("\n== episodes of the round-6 pick (x0.5 above 1.05): log gain vs main, gated days + 10 sessions after")
mult = np.where(ratio > 1.05, .5, 1.)[:, None]; w, _ = fitw(Gv, mult); e = evp(w, Gv, mult)
d = np.log1p(e + bv) - np.log1p(e0 + bv); c = ratio > 1.05
ep = np.zeros(len(ix), int); k = 0; last = -99
for i in np.flatnonzero(c):
    if i > last + 10: k += 1
    ep[i:i + 11] = np.where(ep[i:i + 11] == 0, k, ep[i:i + 11]); last = i
tot = d.sum(); print(f"total log gain {tot:+.4f}; outside episodes {d[ep == 0].sum():+.4f} (weights moved)")
G_ = sorted(((d[ep == j].sum(), j) for j in range(1, k + 1)), reverse=True)
for g, j in G_:
    m_ = ep == j; print(f"  {ix[m_][0].date()} .. {ix[m_][-1].date()} ({c[m_].sum():2d} gated days): {g:+.4f}")
print(f"without the best episode: {tot - G_[0][0]:+.4f}; episodes positive {sum(g > 0 for g, _ in G_)} of {k}")
