# where the switch loses: per episode basket vs wheel (one continuous wheel run), splice, losers removed
import re, numpy as np, pandas as pd
src = open('engine/experiments/wheel_swing_switch.py').read()
exec(src[:src.index('def switch')])
T = T[T.rule.str.contains('4%')]
eps, d = [], sess[0]
for s in sorted(T.sig.unique()):
    if s <= d or s >= sess[-1]: continue   # as switch(): no re-entry on the exit close
    g = T[T.sig == s]; v = basket(g, 1.0); d1 = v.index[-1]
    eps.append((s, d1, len(g), v.iloc[-1] - 1, e0[d1] / e0[s] - 1, (g.r < 0).sum(), g.r.min())); d = d1
E = pd.DataFrame(eps, columns=['sig', 'out', 'n', 'basket', 'wheel', 'losers', 'worst'])
print(f"episodes {len(E)}; basket mean {E.basket.mean()*100:.2f}% wheel mean {E.wheel.mean()*100:.2f}%; basket<wheel {(E.basket<E.wheel).mean()*100:.0f}%")
print(f"sum log basket-wheel: all {np.log((1+E.basket)/(1+E.wheel)).sum()*100:.1f}; losing baskets {np.log((1+E.basket)/(1+E.wheel))[E.basket<0].sum()*100:.1f}; winning {np.log((1+E.basket)/(1+E.wheel))[E.basket>=0].sum()*100:.1f}")
yrs = (sess[-1] - sess[0]).days / 365.25
for lbl, m in (('splice all episodes', E.basket.notna()), ('splice winners only (hindsight)', E.basket >= 0)):
    f = np.prod((1 + E.basket[m]) / (1 + E.wheel[m]))
    print(f"{lbl:34s} CAGR {((e0.iloc[-1]/e0.iloc[0]*f)**(1/yrs)-1)*100:.2f}")
print(E.sort_values('basket').head(8).round(3).to_string())
