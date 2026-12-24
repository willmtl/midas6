"""Paired 21-day block bootstrap (2,000 paths, same blocks for every series) of the held-day extra put (all held days,
7d, fee 0.65, slip 0.25) vs the plain wheel at 1.0x and at 1.2x (about the same CAGR). Sharpe-first view: does the
overlay's higher Sharpe hold across resampled histories, not just in the one realised drawdown?"""
import numpy as np
exec(open('engine/experiments/wheel_extra_put_wing.py').read().split('\nfor name, legs, k in')[0])
from engine.experiments.wheel_overlay_grid import SIT, EQ

H = SIT['held no call'] | SIT['call open']
ser = {'wheel 1.0x': E0, 'wheel 1.2x': EQ[1.2]}
for name, legs in (('put 0.10 x2', (('P', 0.10, -1),)), ('bull put 0.10/0.02 x2', (('P', 0.10, -1), ('P', 0.02, 1)))):
    ser[name], _ = path(H, k=2, legs=legs, fee=0.65, slip=0.25)
R = {k: v.pct_change().fillna(0).values for k, v in ser.items()}
rng = np.random.default_rng(0)
n, B = len(sess), 21
starts = rng.integers(0, n - B + 1, size=(2000, n // B + 1))
idx = (starts[:, :, None] + np.arange(B)).reshape(2000, -1)[:, :n]
st = {}
for k, r in R.items():
    x = r[idx]
    eq = np.cumprod(1 + x, axis=1)
    st[k] = (x.mean(1) / x.std(1) * np.sqrt(252), eq[:, -1] ** (252 / n) - 1, (eq / np.maximum(np.maximum.accumulate(eq, axis=1), 1) - 1).min(1))   # DD from the start equity 1.0
print("sharpe p5/p50/p95 | cagr p50 | max dd p50 / p5")
for k, (sh, cg, dd) in st.items():
    print(f"  {k:22s} {np.percentile(sh, 5):.2f} / {np.median(sh):.2f} / {np.percentile(sh, 95):.2f} | {np.median(cg) * 100:5.1f} | "
          f"{np.median(dd) * 100:6.1f} / {np.percentile(dd, 5) * 100:6.1f}")
for k in ('put 0.10 x2', 'bull put 0.10/0.02 x2'):
    print(f"  {k}: P(Sharpe > wheel) {(st[k][0] > st['wheel 1.0x'][0]).mean():.0%} | vs wheel 1.2x: P(CAGR higher) "
          f"{(st[k][1] > st['wheel 1.2x'][1]).mean():.0%}, P(max DD shallower) {(st[k][2] > st['wheel 1.2x'][2]).mean():.0%}")
