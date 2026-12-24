"""List 12 #5 follow-up on intraday.py's leg_order.csv: abandonment by year, and the leg-order cost only on spreads whose
legs were both firm at 15:50 (so abandonment does not mix a flat book into the held-to-expiry P&L)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd
from _l12 import split, OUT

d = pd.read_csv(f"{OUT}/leg_order.csv", parse_dates=["date"])
F = lambda x: x.to_string(float_format=lambda v: f"{v:.3f}")
y = d.groupby(d.date.dt.year)[["hf_ab", "sf_ab", "sim_ok"]].mean().mul(100)
ok = d[d.sim_ok]
out = [__doc__, "share of days (%) by year: short leg not firm at 15:50 (hedge-first abandons), long leg not firm (short-first "
       "abandons), both firm", F(y),
       f"\nboth legs firm at 15:50: {len(ok)} of {len(d)}",
       "hedge-first minus simultaneous, entry credit per $100 width:", F(split(ok.assign(x=ok.hf - ok.sim), "x")),
       "short-first minus simultaneous:", F(split(ok.assign(x=ok.sf - ok.sim), "x")),
       "|15:35 -> 15:50 spot move| (%) on these days:", F(split(ok.assign(x=100 * ok.move.abs()), "x"))]
txt = "\n".join(out); print(txt)
open(f"{OUT}/leg_order2.txt", "w").write(txt)
