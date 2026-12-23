# Sharpe 4 without shorts: the RSI(2) 15-ETF dip-buy is ~12% invested at 1/15 per name, so its blend weight is mostly bills.
# Carve-out instead: on dip days each firing ETF takes a slot k from the guarded stack+sleeve (no leverage, cap 100%), else 100% stack.
# x = (1 - h) * stack + sum(h_i * R_i) - cost; h = held RSI2 weights (lagged). Raw and excess-of-bills Sharpe, IS / OOS.
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
cap = {}
_run = run
def run(W, R_):
    o = _run(W, R_); cap['W'] = o[1]; return o
for base, gb in (("stack+sleeve guarded", gb), ("live stack only", E.pct_change().fillna(0).reindex(sess).fillna(0))):
  print(base)
  for k in (0, 1 / 15, .1):
      m = mr(BRD, R, k or 1 / 15)[0]; h = cap['W'].shift().fillna(0).sum(1) * bool(k)
      ix = gb.index.intersection(m.index); hh, f = h.reindex(ix).fillna(0), rf.reindex(ix).fillna(0)
      x = (m.reindex(ix).fillna(0) - (1 - hh).clip(lower=0) * f) * bool(k) + (1 - hh) * gb[ix]; e = x - f
      print(f"carve-out slot {k:.2f} (avg RSI2 weight {hh.mean():.0%}): {st(x)} | excess Sharpe {shp(e):.2f} (IS {shp(e[:'2023']):.2f}, OOS {shp(e['2024':]):.2f})")
