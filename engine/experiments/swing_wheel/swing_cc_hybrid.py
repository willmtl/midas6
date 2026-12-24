# Hybrid strike: the higher of the 0.20-delta strike and spot x (1 + m) (swing_cc_otm: +6% OTM beat the rule but one trade lost -13.5).
# Also lists the worst trades of +6% OTM and the hybrid. Output: engine/reports/swing_cc_hybrid.txt
import pandas as pd
import engine.experiments.swing_wheel.swing_cc_intraday as I
from engine.experiments.swing_wheel.swing_cc_otm import per_trade, yr
from engine.experiments.swing_wheel.swing_cc_assign import oos
from engine.experiments.swing_wheel.swing_cc_intraday import G
V = {'rule (0.20 delta, 0.8%)': (None, False, .008), '+6% OTM, 0.8%': (.06, False, .008)}
for m in (.04, .05, .06, .07):
    for p in (.005, .008): V[f'max(0.20 delta, +{m:.0%}), bid >= {p:.1%}'] = (m, True, p)
D = {}
for k, (m, h, p) in V.items():
    I.HYB = h; d = D[k] = per_trade(m, prem=p)
    f = lambda q: (f"sum {d[q].sum():+6.1f} helped {(d[q] > 0).sum():3d} hurt {(d[q] < 0).sum():2d} ({d[q][d[q] < 0].sum():+6.1f}) worst {d[q].min():+5.1f}")
    print(f"{k:34s} IS {f(~oos)} | OOS {f(oos)} | ex-2020 {d[yr != '2020'].sum():+6.1f} | top-3 {d.nlargest(3).sum():+5.1f}", flush=True)
print('\nper year (sum, pt):')
print(pd.DataFrame({k: d.groupby(yr).sum() for k, d in D.items()}).round(1).T.to_string())
print('\nworst 5 trades per variant (ticker, entry, change pt):')
for k, d in D.items():
    print(f"{k:34s} " + '; '.join(f"{G.t[i]} {str(G.d_in[i])[:10]} {v:+.1f}" for i, v in d.nsmallest(5).items()))
