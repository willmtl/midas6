"""TQQQ dip buying + SPY (video 6F95jzSCeTY): buy TQQQ after a few down days, sell on a short bounce; 60% SPY always, TQQQ sleeve
40% when SPY > SMA200 and 50% below, "because mean reversion is stronger in downtrends". Tested here: the dip trade (3 down closes,
buy the close, exit at the first close above the prior high, as mr_entries) on QQQ 1x and a synthetic 3x QQQ (3 x daily return
- 0.95%/yr fee, from 1999, so 2000-02 and 2008 are in), split by SPY above / below its 200-day SMA at entry; 2 bp a trade (6 bp 3x).
Then the video's 60/40-50 book vs 60% SPY + 40% QQQ buy and hold, per era, with the best 10 days removed.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/tqqq_dip_regime.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("all", "1999", "2026"), ("99-13", "1999", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))
spy, qqq = (data.bars(t, "1998-01-01").adj_close for t in ("SPY", "QQQ"))
qh = data.bars("QQQ", "1998-01-01").adj_high
spy = spy.reindex(qqq.index).ffill()
up = spy > spy.rolling(200).mean()
dn = qqq < qqq.shift()
entry = dn & dn.shift() & dn.shift(2)
rq = qqq.pct_change().fillna(0)
r3 = 3 * rq - 0.0095 / 252
held = np.zeros(len(qqq), bool)
trades, pos = [], 0
for i in range(1, len(qqq)):
    if pos and qqq.iloc[i] > qh.iloc[i - 1]:
        pos = 0
        trades.append((k, qqq.index[i]))
    elif not pos and entry.iloc[i]:
        pos, k = 1, qqq.index[i]
    held[i] = pos
held = pd.Series(held, qqq.index)
out = [__doc__.splitlines()[0], ""]
for lev, r, cost in (("QQQ 1x", rq, 2e-4), ("QQQ 3x", r3, 6e-4)):
    t = pd.DataFrame([(a, (1 + r[a:b].iloc[1:]).prod() - 1 - cost, up[a]) for a, b in trades], columns=["d", "ret", "up"]).set_index("d")
    out.append(lev)
    for name, a, z in ERAS:
        for reg, x in (("SPY>SMA200", t[a:z][t[a:z].up].ret), ("SPY<SMA200", t[a:z][~t[a:z].up].ret)):
            pf = x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
            out.append(f"  {name:6s} {reg:10s} n {len(x):3d} win {(x > 0).mean():4.0%} PF {pf:5.2f} mean {x.mean() * 100:+5.2f}% worst {x.min() * 100:+6.1f}%")
    out.append("")
pos = held.shift(fill_value=False).astype(float)
w = np.where(up.shift(fill_value=True), 0.4, 0.5)
book = (0.6 * spy.pct_change().fillna(0) + w * r3 * pos - held.astype(int).diff().abs().fillna(0) * 6e-4 * w)
bench = 0.6 * spy.pct_change().fillna(0) + 0.4 * rq
for sn, d0 in (("video book 60 SPY + 40/50 3x dip", book), ("60 SPY + 40 QQQ hold", bench), ("SPY hold", spy.pct_change().fillna(0))):
    for name, a, z in ERAS:
        x = d0[a:z]
        eq = (1 + x).cumprod()
        out.append(f"  {sn:33s} {name:6s} CAGR {eq.iloc[-1] ** (252 / len(x)) - 1:+6.1%} Sharpe {x.mean() / x.std() * np.sqrt(252):+.2f} "
                   f"maxDD {(eq / eq.cummax() - 1).min():6.1%} CAGR-ex-best10 {(1 + x.drop(x.nlargest(10).index)).prod() ** (252 / len(x)) - 1:+6.1%}")
open("engine/reports/tqqq_dip_regime.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
