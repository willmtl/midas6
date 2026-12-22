# Robustness of the strike-by-moneyness variant (swing_cc_better6: +6% OTM, bid >= 0.8% beat the rule IS and OOS):
# neighbours +5..+8%, with skip-when-up-10%; per-trade tails, ex-2020, top-3 share, per-year sums.
# Output: engine/reports/swing_cc_otm.txt
import pandas as pd
import engine.experiments.swing_wheel.swing_cc_intraday as I
from engine.experiments.swing_wheel.swing_cc_intraday import G, combined
from engine.experiments.swing_wheel.swing_cc_assign import FR, base, oos, settle
I.FETCH = True
def per_trade(otm, **kw):
    I.OTM = otm; r = base.copy()
    for i, (f, dc, en) in FR.items(): r[i] = settle(G.loc[i], combined(G.loc[i], f, dc, en, **kw), en, 'buyback')[0]
    return (r - base) * 100
yr = G.d_in[list(FR)].astype(str).str[:4]
if __name__ == '__main__':
  V = {'rule (0.20 delta, 0.8%)': (None, {})}
  for m in (.05, .06, .07, .08):
      for p in (.005, .008):
          V[f'+{m:.0%} OTM, bid >= {p:.1%}'] = (m, {'prem': p})
          if p == .008: V[f'+{m:.0%} OTM, bid >= 0.8%, skip up >= 10%'] = (m, {'prem': p, 'max_up': .10})
  D = {}
  for k, (m, kw) in V.items():
      d = D[k] = per_trade(m, **{'prem': .008, **kw})
      h = lambda q: (f"sum {d[q].sum():+6.1f} helped {(d[q] > 0).sum():3d} (+{d[q][d[q] > 0].sum():5.1f}) hurt {(d[q] < 0).sum():2d} "
                     f"({d[q][d[q] < 0].sum():+6.1f}) worst {d[q].min():+5.1f}")
      print(f"{k:38s} IS {h(~oos)} | OOS {h(oos)} | ex-2020 {d[yr != '2020'].sum():+6.1f} | top-3 {d.nlargest(3).sum():+5.1f}", flush=True)
  print('\nper year (sum, pt):')
  print(pd.DataFrame({k: d.groupby(yr).sum() for k, d in D.items()}).round(1).T.to_string())
