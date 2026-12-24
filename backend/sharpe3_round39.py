"""Sharpe-3 round 39: implied-vs-forecast volatility gates on turbulence-gated p4 + .5 EY (backlog 5, 6).
Implied = FRED VXNCLS (Nasdaq-100 30d implied vol, close), applied the next day. GARCH(1,1) on QQQ daily returns, grid-fit on 2005-2019 only,
variance-targeted; forecast = average variance over the next 21 days. Premiums: VXN - GARCH forecast, VXN - realized 21d vol.
Gate = halve p4 when the premium is in its trailing 252d bottom/top decile."""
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
g = p4.where(~hot, p4 * .5)

q = pd.read_sql("select date, close from core_candle where ticker = 'QQQ' and date >= '2005-01-01' order by date", connection, index_col="date", parse_dates=["date"]).close.pct_change().dropna()
def garch(r, a, b):
    v = np.empty(len(r)); v[0] = lr = r[:"2019"].var()
    w = lr * (1 - a - b)
    for i in range(1, len(r)):
        v[i] = w + a * r.iloc[i - 1] ** 2 + b * v[i - 1]
    return pd.Series(v, r.index), lr
best = max(((a, b) for a in np.arange(.02, .21, .02) for b in np.arange(.70, .99, .01) if a + b < .995),
           key=lambda ab: (lambda v: -(np.log(v) + q.values ** 2 / v)[q.index.year <= 2019].sum())(garch(q, *ab)[0].values))
v, lr = garch(q, *best)
p = sum(best)
v1 = lr * (1 - p) + best[0] * q ** 2 + best[1] * v
f21 = np.sqrt((lr + (v1 - lr) * (1 - p ** 21) / (21 * (1 - p))) * 252)
vxn = pd.read_csv("_vxn.csv", parse_dates=["date"]).set_index("date").value.dropna() / 100
rv = q.rolling(21).std() * 252 ** .5
print(f"GARCH fit 2005-2019: alpha {best[0]:.2f} beta {best[1]:.2f}; corr(VXN, GARCH21) {vxn.corr(f21):.2f}")
prem = {"VXN - GARCH": (vxn - f21).dropna(), "VXN - realized": (vxn - rv).dropna()}
rows = [("turbulence (reference)", g)]
for name, s in prem.items():
    s1 = s.shift(1).reindex(p4.index)
    for tail, m in (("bottom", s1 < s.rolling(252).quantile(.1).shift(1).reindex(p4.index)), ("top", s1 > s.rolling(252).quantile(.9).shift(1).reindex(p4.index))):
        print(f"{name:15} {tail} decile days IS {m[I].sum()} OOS {m[O].sum()}: p4 inside IS {sr(p4[I][m[I]]):.2f} OOS {sr(p4[O][m[O]]):.2f} | outside IS {sr(p4[I][~m[I]]):.2f} OOS {sr(p4[O][~m[O]]):.2f}")
        rows.append((f"{name} {tail} x.5", g.where(~m, g * .5)))
for name, x in rows:
    b = x + .5 * z
    print(f"{name:26} + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
# consistent in both halves for VXN - GARCH: size up in the top decile, down in the bottom one
s = prem["VXN - GARCH"]; s1 = s.shift(1).reindex(p4.index)
top, bot = s1 > s.rolling(252).quantile(.9).shift(1).reindex(p4.index), s1 < s.rolling(252).quantile(.1).shift(1).reindex(p4.index)
print(f"top-decile overlap with turbulence-hot: IS {(top & hot)[I].sum()} OOS {(top & hot)[O].sum()}; bottom: IS {(bot & hot)[I].sum()} OOS {(bot & hot)[O].sum()}")
m = top[O]; x = p4[O][m]
print(f"top decile OOS without its 5 best days {sr(x.drop(x.nlargest(5).index)):.2f}; by year", {y: round(sr(v), 2) for y, v in x.groupby(x.index.year)})
for u in (1.25, 1.5, 2):
    for dn in (1, .5):
        w = pd.Series(1.0, p4.index).where(~top, u).where(~bot, dn)
        b = g * w + .5 * z
        print(f"top x{u} bottom x{dn:<4} + turb + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f} by year", {y: round(sr(v), 2) for y, v in b.groupby(b.index.year)})
