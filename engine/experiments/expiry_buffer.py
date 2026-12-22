"""Expiry-day buffer for wheel_live (RESEARCH_LOG TODO 2026-12-21 item 4): the bot decides ITM/OTM on the ~15:45 spot, so a short
put a few cents OTM then is left to expire and can be assigned at the 16:00 close. QQQ 5-min bars (Polygon, raw) 2020-03..2026:
spot at 15:45 = open of the 15:45 bar, close = close of the 15:55 bar. For a put whose strike is d% below the 15:45 spot,
P(close < strike) = P(15:45->16:00 return < -d). Per buffer b (treat within b% as ITM: roll / close): how often the rule acts
(spot within b) and how many assignments it still misses (strike more than b below, close below). Fridays and all sessions.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/expiry_buffer.py"""
import numpy as np
import pandas as pd
from engine import data

days = data.bars("QQQ", "2020-03-01").index
rows = []
for d in days:
    b = data.bars_5m("QQQ", d.date())
    t = b.index.strftime("%H:%M")
    if "15:45" in t and "15:55" in t:
        rows.append((d, b.open[t == "15:45"].iloc[0], b.close[t == "15:55"].iloc[0]))
r = pd.DataFrame(rows, columns=["d", "s1545", "c"]).set_index("d")
r["ret"] = (r.c / r.s1545 - 1) * 100
out = [__doc__, f"sessions {len(r)} ({r.index[0]:%Y-%m-%d}..{r.index[-1]:%Y-%m-%d})"]
for name, x in [("all", r), ("Fridays", r[r.index.dayofweek == 4])]:
    q = x.ret.quantile([.005, .01, .05, .25, .5, .75, .95, .99, .995]).round(3)
    out += [f"\n{name}: n {len(x)}, 15:45->16:00 return % quantiles", q.to_string(),
            "P(return < -d): d% " + "  ".join(f"{d}: {(x.ret < -d).mean():.3f}" for d in [0.05, 0.1, 0.2, 0.3, 0.5, 1.0])]
    for half, y in [("2020-23", x[:"2023"]), ("2024+", x["2024":])]:
        out.append(f"  {half}: n {len(y)}, P<-0.1 {(y.ret < -.1).mean():.3f}, P<-0.3 {(y.ret < -.3).mean():.3f}, worst {y.ret.min():.2f}")
print("\n".join(out))
open("engine/reports/expiry_buffer.md", "w").write("```\n" + "\n".join(out) + "\n```\n")
