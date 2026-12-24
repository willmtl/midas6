"""Named cells of the noise_band_explore grid (paper rules with one change each): sides/yr, IS | OOS Sharpe at 0.5 and 1 bp,
OOS Sharpe without the top 5 days.  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/noise_band_explore_cells.py"""
from engine.experiments.vwap_fade import bars1
from engine.experiments.noise_band_perfect import frame, sh, IS, OOS
from engine.experiments.noise_band_explore import run2

F = frame(bars1('QQQ'))
cells = {'paper': (1., 30, 'paper', False, False), 'skip low vol': (1., 30, 'paper', False, True),
         'once per day': (1., 30, 'paper', True, False), 'hold to close': (1., 30, 'hold', False, False),
         'hourly checks': (1., 60, 'paper', False, False), 'band 1.5': (1.5, 30, 'paper', False, False),
         'band 2': (2., 30, 'paper', False, False), 'hourly + skip low vol': (1., 60, 'paper', False, True)}
for lab, g in cells.items():
    r1, s = run2(F, *g)
    r5 = run2(F, *g, cost=.5e-4)[0]
    o = r1[OOS]
    print(f"{lab}: sides/yr {s.sum() / len(s) * 252:.0f} | 1bp IS {sh(r1[IS]):+.2f} OOS {sh(o):+.2f} | 0.5bp IS {sh(r5[IS]):+.2f} OOS {sh(r5[OOS]):+.2f}"
          f" | OOS 1bp without top 5 days {sh(o.drop(o.nlargest(5).index)):+.2f} | break-even {run2(F, *g, cost=0)[0].sum() / s.sum() * 1e4:+.2f}bp")
