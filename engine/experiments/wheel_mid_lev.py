"""More money path, 2026-12-19 (user: "we want to do more money"): final wheel at bid/ask vs mid fills (user gets mid on
QQQ options at IBKR) x put leverage 1.0 / 1.25 / 1.5 / 2.0 (margin; negative cash pays T-bill + 1%).
fill=0.5: sells and buy-backs at mid; expiry and assignment unchanged.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/wheel_mid_lev.py"""
import os
from engine.experiments.wheel_roll_untested import W, stats

out, IS, OOS = [], lambda e: e[e.index <= '2023-12-31'], lambda e: e[e.index >= e.index[e.index < '2024'][-1]]
for f in (0.0, 0.5):
    for lev in (1.0, 1.25, 1.5, 2.0):
        e = W(fill=f, lev=lev)[0]; s, s1, s2 = stats(e), stats(IS(e)), stats(OOS(e))
        out.append(f"{'mid' if f else 'bid/ask':8s} lev {lev:4.2f}  {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f}"
                   f"   IS {s1['cagr'] * 100:6.2f}/{s1['sharpe']:4.2f}  OOS {s2['cagr'] * 100:6.2f}/{s2['sharpe']:4.2f}")
out.insert(0, "fills    leverage    CAGR Sharpe    DD    IS 2020-23 CAGR/Shp   OOS 2024+")
_tmp = str('engine/reports/wheel_mid_lev.txt') + ".tmp"
open(_tmp, 'w').write('\n'.join(out) + '\n')
os.replace(_tmp, 'engine/reports/wheel_mid_lev.txt')
print('\n'.join(out))
