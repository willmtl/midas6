"""Sharpe-3 round 41: swap the wheel leg in p4 for each wheel variant from engine/experiments/sharpe3_wheel_items.py (_wheel_r41.csv).
p4' = p4 - stack + (variant wheel + A + D + H + adj + mgn legs), shortcut: legs stay normalized by the live wheel equity.
Then the round-33 turbulence gate and + .5 EY; reference = the live wheel through the same path."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
sr = lambda x: x.mean() / x.std() * 252 ** .5
nb = lambda x: sr(x.drop(x.nlargest(10).index))
I, O = slice("2020-03-03", "2022"), slice("2023", None)
E = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "TLT", "GLD"]
px = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2018-01-01' and ticker in {tuple(E)}", connection)
R = px.pivot(index="date", columns="ticker", values="close").pipe(lambda c: c.set_axis(pd.to_datetime(c.index))).sort_index().pct_change(fill_method=None).dropna()
t = pd.Series({dd: (lambda x, h: float((x - h.mean()) @ np.linalg.pinv(h.cov()) @ (x - h.mean())))(R.iloc[i], R.iloc[i - 252:i]) for i, dd in enumerate(R.index) if i >= 252})
hot = (t > t.rolling(252, min_periods=126).quantile(.9)).shift(1).reindex(p4.index).fillna(False).astype(bool)
ey = pd.read_csv("_eq_factor.csv", index_col=0, parse_dates=True)["earnings yield"].reindex(p4.index).fillna(0)
z = ey * .1 / (ey[I].std() * 252 ** .5)
w = pd.read_csv("_stack_equity.csv", index_col=0, parse_dates=True).filter(regex="take 4x, wait").iloc[:, 0].pct_change().reindex(p4.index).fillna(0)
L = pd.read_parquet("engine/.cache/studies/ttt_stack_legs.parquet")
L = L[[c for c in ("wheel", "A", "D", "H", "adj", "mgn") if c in L]].reindex(p4.index).fillna(0)
import sys
V = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "_wheel_r41.csv", index_col=0, parse_dates=True).reindex(p4.index).fillna(0)
V["live"] = V.get("live", L.wheel)  # later rounds reuse the cached live leg
k = L.wheel[I].std() / pd.read_csv("_wheel_r41.csv", index_col=0, parse_dates=True)["live"].reindex(p4.index).fillna(0)[I].std()  # one scale for all variants: lev-1 runs to the stack leg size
print(f"live variant vs cached wheel leg: corr {V['live'].corr(L.wheel):.3f}, scale {k:.2f}")
V = V * k
rest = p4 - w + L.drop(columns="wheel").sum(axis=1)
for name in V:
    x = rest + V[name]
    g = x.where(~hot, x * .5) + .5 * z
    print(f"{name:20} wheel alone IS {sr(V[name][I]):.2f} OOS {sr(V[name][O]):.2f} | p4' IS {sr(x[I]):.2f} OOS {sr(x[O]):.2f} | + turb + .5 EY IS {sr(g[I]):.2f} OOS {sr(g[O]):.2f} no-10-best {nb(g[O]):.2f}")
