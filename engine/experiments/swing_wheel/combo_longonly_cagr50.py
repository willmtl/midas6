"""Long-only combo to >= 50% CAGR (goal 2026-12-25 "at least 50% cagr"). Streams from combo_longonly3.py (excess over bills): G guarded
stack+swing, P shares on swing entries, buyback day trade (bb), noise-band QQQ long-only (nb). Three routes:
1) leverage the IS-best mix (G .4 P .1 bb .1 nb .4), borrow at bills + 0.5% on everything above 1x;
2) overlay: G at 1x overnight, intraday legs (nb, bb) on top: they hold no position overnight, so they need day margin only
   (charged 0.5%/yr on their weight anyway), P on top charged borrow;
3) the overlay weights picked on IS CAGR with IS maxDD >= -12%, then OOS read once.
Usage: QUOTE=15:50 TK=QQQ THREADS=1 python -u -m engine.experiments.swing_wheel.combo_longonly_cagr50"""
import itertools
import numpy as np
import pandas as pd

src = open('engine/experiments/swing_wheel/combo_longonly3.py').read()
exec(src[:src.index('print("IS corr')])
S.assign(bill=bill).to_parquet('engine/.cache/combo_longonly3_S.parquet')
ex = lambda w, lev: S[list(w)] @ pd.Series(w) - max(lev - 1, 0) * .005 / 252
x0 = {'G': .4, 'P': .1, 'bb': .1, 'nb': .4}
for L in (1.5, 2, 2.5, 3): row(f'IS-best mix x{L}', L * (S[list(x0)] @ pd.Series(x0)) - (L - 1) * .005 / 252)
print()
for p, b_, n in ((.1, .1, .4), (.2, .1, .4), (.1, .2, .6), (.2, .2, .8), (.3, .2, 1.)):
    row(f'overlay G 1 + P {p} + bb {b_} + nb {n}', S.G + p * S.P + b_ * S.bb + n * S.nb - (p + b_ + n) * .005 / 252)
dd = lambda e: ((1 + e + bill[e.index]).cumprod() / (1 + e + bill[e.index]).cumprod().cummax() - 1).min()
best = None
for g_, p, b_, n in itertools.product((.8, 1, 1.25, 1.5), (0, .1, .2, .3), (0, .1, .2, .3), (0, .2, .4, .6, .8, 1)):
    e = g_ * S.G + p * S.P + b_ * S.bb + n * S.nb - (max(g_ + p - 1, 0) + b_ + n) * .005 / 252
    if dd(e[IS]) >= -.12 and (best is None or cagr(e[IS] + bill[IS]) > best[0]): best = (cagr(e[IS] + bill[IS]), (g_, p, b_, n), e)
print(f"\nIS-picked (max IS CAGR, IS DD >= -12%): G {best[1][0]} P {best[1][1]} bb {best[1][2]} nb {best[1][3]}"); row('  ', best[2])
