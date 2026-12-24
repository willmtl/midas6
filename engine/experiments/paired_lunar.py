"""Two Quantpedia-listed timing rules on daily data 2017-2026:
- Paired switching (Maewal & Bock 2011, "Paired-switching for tactical portfolio allocation"): each quarter hold
  whichever of the pair had the higher return last quarter; pairs SPY/TLT, QQQ/TLT, QQQ/IEF. 5 bp per side.
- Lunar cycle (Yuan, Zheng & Zhu 2006, JEF "Are investors moonstruck?"): returns are higher in the 15 days around the
  new moon than around the full moon. Phase from the 2000-01-06 18:14 UTC new moon, synodic month 29.530589 days;
  long SPY / QQQ only on new-moon-window days (phase within +-7.4 days of new moon), else cash, vs the opposite.
CAGR / Sharpe [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/paired_lunar.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return

COST = 5e-4
px = pd.DataFrame({t: total_return(t, "2016-01-01")[0] for t in ('SPY', 'QQQ', 'TLT', 'IEF')})
nxt = px.pct_change().shift(-1)['2017':].iloc[:-1]


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print("[all | <=2021 | 2022+]\npaired switching")
q = px.resample('QE').last()
for a, b in (('SPY', 'TLT'), ('QQQ', 'TLT'), ('QQQ', 'IEF')):
    pick = (q[a].pct_change() > q[b].pct_change()).astype(float).reindex(px.index, method='ffill').shift().reindex(nxt.index)
    x = pick * nxt[a] + (1 - pick) * nxt[b] - pick.diff().abs().fillna(0) * 2 * COST
    print(f"  {a}/{b}: switch {show(x)}\n  {'':8s}{a} hold {show(nxt[a])}")
print("lunar")
age = ((nxt.index + pd.Timedelta(hours=16) - pd.Timestamp('2000-01-06 18:14')).total_seconds() / 86400 + 1) % 29.530589   # +1: the return is earned over the next day
new = (age < 7.38) | (age > 29.530589 - 7.38)
for t in ('SPY', 'QQQ'):
    print(f"  {t} new-moon days {show(nxt[t].where(new, 0))}\n      full-moon days {show(nxt[t].where(~new, 0))}")
