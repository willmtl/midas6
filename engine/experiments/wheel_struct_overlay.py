"""Gated ratio / BWB / jade trades from ratio_lizard.py (OUT=...pkl) overlaid on the final wheel, k structures per 100
shares of wheel notional (wheel_ratio_overlay.py method), vs the wheel at the constant leverage giving the same max DD.
Gates are the ratio_lizard flags at the decision close (filter on the ungated trade list). [all | IS <= 2023 | OOS 2024+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_struct_overlay.py a.pkl b.pkl ..."""
import sys
import numpy as np
import pandas as pd
from engine.experiments.wheel import stats
from engine.experiments.wheel_held_spread import sess, IS, OOS, lev, e, overlay

PICKS = {'put ratio 1x0.30 / 2x0.15': ('all', 'VIX/VXV<0.9'), 'put ratio 1x0.45 / 2x0.25': ('all', 'VIX/VXV<0.9', 'QQQ>50d'),
         'put BWB 0.40 / 2x0.25 / 0.05': ('all', 'SPY>200d', 'QQQ>200d'), 'jade lizard P0.20 C0.20/0.10': ('all', 'QQQ>50d'),
         'short put 0.20': ('all',)}
fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
grid = {L: stats(lev(L)[0].reindex(sess).ffill()) for L in np.round(np.arange(0.5, 2.51, 0.1), 2)}   # 0.5-2.5x: a 1.0-2.0x grid clamps shallow-DD overlays into a false edge
dds, cg = np.array([-grid[L]['max_dd'] for L in grid]), np.array([grid[L]['cagr'] for L in grid])
o = np.argsort(dds); dds, cg = dds[o], cg[o]   # np.interp needs ascending x
print(f"final wheel {fs(e)} | {fs(e[IS])} | {fs(e[OOS])}")
print("[all | IS | OOS] cagr / sharpe / max dd | n | lev at same DD: cagr | edge cagr pts")
for f in sys.argv[1:]:
    r = pd.read_pickle(f)
    for kind, gates in PICKS.items():
        for gn in gates:
            g0 = r[(r.kind == kind) & r[gn]]
            sp = [(d, x.xd, x.p) for d, x in g0.iterrows() if d in e.index and x.xd in e.index]
            for k in (0.5, 1, 2):
                g = overlay(sp, k); s = stats(g)
                L = np.interp(-s['max_dd'], dds, cg)
                print(f"  {f.split('/')[-1][:10]:10s} {kind[:24]:24s} {gn:11s} k{k} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | {len(sp):3d} | {L * 100:6.2f} | {(s['cagr'] - L) * 100:+.2f}", flush=True)
