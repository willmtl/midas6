"""Why the held-day bull put spread lowers the wheel's max DD: the DD window of each curve, held/no-call share inside it,
and the spread's own P&L there (spread curve / wheel curve)."""
import pandas as pd
exec(open('engine/experiments/wheel_spread_lev.py').read().replace('(1.0, 1.1, 1.2, 1.25, 1.3, 1.5)', '(1.0,)'))
for nm, c in (('wheel', e), ('+ spread', g)):
    dd = c / c.cummax() - 1
    lo = dd.idxmin(); hi = c[:lo].idxmax()
    w = slice(hi, lo)
    print(f"{nm}: DD {dd.min():.2%} from {hi:%Y-%m-%d} to {lo:%Y-%m-%d}; held {held[w].mean():.0%}, held no call {hn[w].mean():.0%} of days; "
          f"wheel {e[lo] / e[hi] - 1:+.2%}, + spread {g[lo] / g[hi] - 1:+.2%}, spread share {(g / e)[lo] / (g / e)[hi] - 1:+.2%}", flush=True)
r = (g / e).pct_change()
dd = e / e.cummax() - 1
for nm, m in (('wheel in DD > 5%', dd < -0.05), ('wheel DD 0-5%', (dd >= -0.05) & (dd < 0)), ('wheel at high', dd == 0)):
    print(f"spread daily P&L when {nm}: {r[m].mean() * 252:+.2%}/yr over {m.sum()} days", flush=True)
