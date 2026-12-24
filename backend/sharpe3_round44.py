"""Sharpe-3 round 44: short-side sleeves (engine/experiments/sharpe3_short_sleeve.py, _short_r44.csv) added to the turbulence-gated
four-signal portfolio + .5 earnings yield. Sleeve scaled to 10% IS vol; weight picked on IS from 0.1-1.0, then read OOS."""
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
base = p4.where(~hot, p4 * .5) + .5 * z
print(f"reference IS {sr(base[I]):.2f} OOS {sr(base[O]):.2f} no-10-best {nb(base[O]):.2f}")
S = pd.read_csv("_short_r44.csv", index_col=0, parse_dates=True).reindex(p4.index).fillna(0)
for nm in S:
    x = S[nm] * .1 / (S[nm][I].std() * 252 ** .5)
    yr = x.groupby(x.index.year).apply(sr).round(2).to_dict()
    ws = {w: sr((base + w * x)[I]) for w in np.arange(.1, 1.01, .1)}
    w = max(ws, key=ws.get)
    b = base + w * x
    print(f"{nm:45} alone IS {sr(x[I]):.2f} OOS {sr(x[O]):.2f} corr {x.corr(base):.2f} | by year {yr}")
    print(f"{'':45} IS-picked w {w:.1f}: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f} no-10-worst {sr(b[O].drop(b[O].nsmallest(10).index)):.2f}")
