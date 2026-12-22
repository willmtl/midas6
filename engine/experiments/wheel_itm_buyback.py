"""Avoid assignment (2026-12-19, user: put in profit but about to be assigned): on the final wheel, buy back a put that
closes in the money at expiry (lag 0, expiry close ask) or the session before (lag 1, that close's ask), then sell the
next put as usual; vs taking the shares. part=(frac, lag) in wheel(); rolled/assigned counts from the log.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/wheel_itm_buyback.py"""
import os
from engine.experiments.wheel_roll_untested import W, stats

out, IS = [], lambda e: e[e.index <= '2023-12-31']
for k, p in {'final wheel (take assignment)': None, 'buy back ITM put at expiry close': (1.0, 0),
             'buy back ITM put the close before expiry': (1.0, 1), 'buy back half at expiry close': (0.5, 0)}.items():
    e, log = W(part=p); s = stats(e); s1, s2 = stats(IS(e)), stats(e[e.index >= e.index[e.index < '2024'][-1]])  # OOS from the 2023 year-end close
    n = lambda tag: sum(x[1] == tag for x in log)
    out.append(f"{k:42s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f}   IS {s1['cagr'] * 100:6.2f}/{s1['sharpe']:4.2f}"
               f"  OOS {s2['cagr'] * 100:6.2f}/{s2['sharpe']:4.2f}  bought {n('part'):3d} assigned {n('assigned'):3d}")
out.insert(0, f"{'variant':42s}   CAGR Sharpe    DD    IS 2020-23 CAGR/Shp   OOS 2024+")
_tmp = str('engine/reports/wheel_itm_buyback.txt') + ".tmp"
open(_tmp, 'w').write('\n'.join(out) + '\n')
os.replace(_tmp, 'engine/reports/wheel_itm_buyback.txt')
print('\n'.join(out))
