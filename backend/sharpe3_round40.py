"""Sharpe-3 round 40: per-leg sizing of the live stack inside p4 (backlog 13 half-Kelly, 14 leg risk budget).
p4 = stack (weight 1) + sleeves (sharpe3.py), so p4' = p4 - stack + sum(w_leg * leg). Legs from engine/.cache/studies/ttt_stack_legs.parquet
(wheel, A, D, H, adj, mgn; each leg $ P&L / wheel-alone equity). Weights fit on IS only, then scaled so the new stack has the IS vol of the old one.
Then the round-33 turbulence gate and + .5 EY, as the reference."""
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
s0 = L.sum(axis=1)
print(f"sum of legs vs stack: corr {s0.corr(w):.3f}, IS Sharpe {sr(s0[I]):.2f} / {sr(w[I]):.2f}, OOS {sr(s0[O]):.2f} / {sr(w[O]):.2f}")
print(pd.DataFrame({"IS": L[I].apply(sr), "OOS": L[O].apply(sr), "IS vol": L[I].std() * 252 ** .5}).round(2).to_string())
print("leg corr IS\n", L[I].corr().round(2).to_string())
sleeves = p4 - w
legs = [c for c in L if c not in ("adj", "mgn")]  # adj and mgn are costs: keep at 1
fixed = L.drop(columns=legs).sum(axis=1)
mu, C = L[legs][I].mean(), L[legs][I].cov()
cands = {"live (all legs 1)": pd.Series(1.0, legs),
         "half-Kelly diagonal": mu / np.diag(C),
         "mean-variance (full cov)": pd.Series(np.linalg.pinv(C.values) @ mu.values, legs),
         "inverse vol": 1 / np.sqrt(np.diag(C)) * pd.Series(1.0, legs),
         }
v = 1 / np.sqrt(np.diag(C))  # equal risk contribution: v_i * (C v)_i equal across legs
for _ in range(500):
    rc = np.maximum(v * (C.values @ v), 1e-12)
    v = v * np.sqrt(rc.mean() / rc)
cands["equal risk contribution"] = pd.Series(v, legs)
for name, wt in cands.items():
    wt = wt.clip(lower=0)
    st = L[legs] @ wt
    st = st * (s0[I].std() / (st[I] + fixed[I]).std()) if name != "live (all legs 1)" else st
    for shrink in ((1.0,) if name.startswith("live") else (1.0, .5)):
        nw = shrink * st + (1 - shrink) * L[legs].sum(axis=1) + fixed
        q = sleeves + nw
        g = q.where(~hot, q * .5)
        b = g + .5 * z
        ws = (wt * (s0[I].std() / (st[I] + fixed[I]).std()) if not name.startswith("live") else wt).round(2).to_dict()
        print(f"{name:26} shrink {shrink}: weights {ws} | stack IS {sr(nw[I]):.2f} OOS {sr(nw[O]):.2f} | turb + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
