"""VIX / VIX3M term-structure switch (YouTube staple; search on the goal's suggestion): hold SPY or QQQ the next day when VIX closes
below VIX3M (contango), else cash. Also a stricter 0.9 cut-off, and the mirror (hold only in backwardation). Signal at the close,
held from the next close (no look-ahead); 2 bp per switch; price only (bars are not dividend-adjusted, cash earns 0). Per era,
2008+ (VXVCLS starts Dec 2007), with the best 10 days' share, as no-average-verdicts asks.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/vix_ts_switch.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("all", "2008", "2026"), ("08-13", "2008", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))
ratio = (data.fred("VIXCLS") / data.fred("VXVCLS")).dropna()
out = [__doc__.splitlines()[0], f"ratio < 1 on {(ratio < 1).mean():.0%} of days, < 0.9 on {(ratio < 0.9).mean():.0%}", ""]
for tk in ("SPY", "QQQ"):
    c = data.bars(tk, "2007-06-01").adj_close
    r = c.pct_change()
    q = ratio.reindex(c.index).ffill()
    out.append(tk)
    for sn, hold in (("buy and hold", pd.Series(1.0, c.index)), ("hold if ratio < 1", (q < 1).astype(float)),
                     ("hold if ratio < 0.9", (q < 0.9).astype(float)), ("hold if ratio >= 1", (q >= 1).astype(float))):
        pos = hold.shift().fillna(0)
        d = (r * pos - pos.diff().abs() * 2e-4).fillna(0)
        for name, a, z in ERAS:
            x = d[a:z]
            eq = (1 + x).cumprod()
            out.append(f"  {sn:20s} {name:6s} CAGR {eq.iloc[-1] ** (252 / len(x)) - 1:+6.1%} Sharpe {x.mean() / x.std() * np.sqrt(252):+.2f} "
                       f"maxDD {(eq / eq.cummax() - 1).min():6.1%} in {pos[a:z].mean():4.0%} "
                       f"CAGR-ex-best10 {((1 + x.drop(x.nlargest(10).index)).prod()) ** (252 / len(x)) - 1:+6.1%}")
    out.append("")
open("engine/reports/vix_ts_switch.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
