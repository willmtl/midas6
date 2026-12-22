# Full check of "skip sales once the trade is up >= 10%" vs the rule (buyback settlement): thresholds 6-14%, per-year
# sums, tails (trades helped/hurt, worst change), ex-2020, and stacked with the RSI-leg bid floor.
# Output: engine/reports/swing_cc_skip10.txt
import pandas as pd
from engine.experiments.swing_wheel.swing_cc_intraday import G, combined
from engine.experiments.swing_wheel.swing_cc_assign import FR, base, oos, settle
def per_trade(**kw):
    r = base.copy()
    for i, (f, dc, en) in FR.items(): r[i] = settle(G.loc[i], combined(G.loc[i], f, dc, en, **kw), en, 'buyback')[0]
    return (r - base) * 100
yr = G.d_in[list(FR)].astype(str).str[:4]
V = {'rule': {}, **{f'skip up >= {u:.0%}': {'max_up': u} for u in (.06, .08, .10, .12, .14)},
     'skip up >= 10% + RSI leg bid >= 0.4%': {'max_up': .10, 'rsi_prem': .004}}
D = {k: per_trade(prem=.008, **kw) for k, kw in V.items()}
for k, d in D.items():
    h = lambda m: (f"sum {d[m].sum():+6.1f} helped {(d[m] > 0).sum():3d} (+{d[m][d[m] > 0].sum():5.1f}) hurt {(d[m] < 0).sum():2d} "
                   f"({d[m][d[m] < 0].sum():+5.1f}) worst {d[m].min():+5.1f} best {d[m].max():+5.1f}")
    print(f"{k:38s} IS {h(~oos)} | OOS {h(oos)} | ex-2020 {d[yr != '2020'].sum():+6.1f} | top-3 share {d.nlargest(3).sum() / d.sum() * 100:4.0f}%", flush=True)
print('\nper year (sum, pt):')
print(pd.DataFrame({k: d.groupby(yr).sum() for k, d in D.items()}).round(1).to_string())
