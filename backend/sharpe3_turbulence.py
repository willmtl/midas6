"""Sharpe-3 round 33: turbulence gate on p4 (Kritzman-Li 2010). Turbulence = Mahalanobis distance of today's sector-ETF returns from their trailing
252d mean/covariance; known after the close, applied the next day. p4 weight = g on days after turbulence above its trailing 252d q-quantile, else 1."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
E = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "TLT", "GLD"]
px = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2018-01-01' and ticker in {tuple(E)}", connection)
R = px.pivot(index="date", columns="ticker", values="close").pipe(lambda c: c.set_axis(pd.to_datetime(c.index))).pct_change(fill_method=None).dropna()
t = pd.Series({d: (lambda x, h: float((x - h.mean()) @ np.linalg.pinv(h.cov()) @ (x - h.mean())))(R.iloc[i], R.iloc[i - 252:i]) for i, d in enumerate(R.index) if i >= 252})
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
sr = lambda x: x.mean() / x.std() * 252 ** .5
nb = lambda x: sr(x.drop(x.nlargest(10).index))
I, O = slice("2020-03-03", "2022"), slice("2023", None)
print("ETFs found:", list(R.columns))
print(f"p4          IS {sr(p4[I]):.2f} OOS {sr(p4[O]):.2f} no-10-best {nb(p4[O]):.2f}")
for q in (.8, .9, .95):
    hot = (t > t.rolling(252, min_periods=126).quantile(q)).shift(1).reindex(p4.index).fillna(False).astype(bool)
    print(f"q {q}: p4 on hot days S {sr(p4[hot]):.2f} ({hot.mean():.0%} of days), other days {sr(p4[~hot]):.2f}")
    for g in (0, .5):
        x = p4.where(~hot, p4 * g)
        print(f"  gate {g}: IS {sr(x[I]):.2f} OOS {sr(x[O]):.2f} no-10-best {nb(x[O]):.2f}")
hot = (t > t.rolling(252, min_periods=126).quantile(.9)).shift(1).reindex(p4.index).fillna(False).astype(bool)
x = p4.where(~hot, p4 * .5)  # picked on IS: q .9, gate .5
print(f"p4 on hot days: IS {sr(p4[I][hot[I]]):.2f} OOS {sr(p4[O][hot[O]]):.2f}; other days IS {sr(p4[I][~hot[I]]):.2f} OOS {sr(p4[O][~hot[O]]):.2f}")
print("by year gated", {y: round(sr(g), 2) for y, g in x.groupby(x.index.year)}, "\nby year p4   ", {y: round(sr(g), 2) for y, g in p4.groupby(p4.index.year)})
ey = pd.read_csv("_eq_factor.csv", index_col=0, parse_dates=True)["earnings yield"].reindex(p4.index).fillna(0)
z = ey * .1 / (ey[I].std() * 252 ** .5)
for name, b in (("p4 + .5 EY", p4 + .5 * z), ("gated p4 + .5 EY", x + .5 * z), ("gate on blend", (p4 + .5 * z).where(~hot, (p4 + .5 * z) * .5))):
    print(f"{name:17} IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
# tradable version: p4 holds option positions that resize only at roll, so halving it daily is an upper bound. Instead, on hot days short QQQ
# for half of p4's trailing 63d beta to QQQ; 2 bp per side on the QQQ notional traded.
q = pd.read_sql("select date, close from core_candle where ticker = 'QQQ' and date >= '2019-01-01'", connection, index_col="date", parse_dates=["date"]).close.pct_change().reindex(p4.index)
beta = (p4.rolling(63).cov(q) / q.rolling(63).var()).shift(1)
print(f"p4 beta to QQQ: median {beta.median():.2f}, corr {p4.corr(q):.2f}")
for f in (.5, 1):
    hq = (-f * beta).where(hot, 0).fillna(0)
    h = p4 + hq * q - hq.diff().abs().fillna(0) * .0002
    b = h + .5 * z
    print(f"QQQ hedge {f} beta on hot days: p4 IS {sr(h[I]):.2f} OOS {sr(h[O]):.2f} no-10-best {nb(h[O]):.2f} | + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
# round 34: absorption ratio (Kritzman 2011): share of variance in the top 2 eigenvectors of the trailing 252d covariance (same 11 ETFs);
# shift = (15d mean AR - 252d mean AR) / 252d std of AR; hot when shift > s. Picked on IS, alone and OR-ed with turbulence.
ar = pd.Series({d: (lambda e: e[-2:].sum() / e.sum())(np.linalg.eigvalsh(R.iloc[i - 252:i].cov())) for i, d in enumerate(R.index) if i >= 252})
shift = (ar.rolling(15).mean() - ar.rolling(252, min_periods=126).mean()) / ar.rolling(252, min_periods=126).std()
for s in (.5, 1, 1.5):
    ah = (shift > s).shift(1).reindex(p4.index).fillna(False).astype(bool)
    for name, m in (("AR", ah), ("AR or turb", ah | hot)):
        g = p4.where(~m, p4 * .5); b = g + .5 * z
        print(f"{name:10} s {s}: {m.mean():.0%} days, p4 hot-day S IS {sr(p4[I][m[I]]):.2f} OOS {sr(p4[O][m[O]]):.2f} | gated IS {sr(g[I]):.2f} OOS {sr(g[O]):.2f} | + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
# AR sign is reversed (p4 earns more on high-AR days in both halves): size up to u on AR days, keep the turbulence half-gate; picked on IS
for s in (.5, 1):
    ah = (shift > s).shift(1).reindex(p4.index).fillna(False).astype(bool)
    for u in (1.25, 1.5):
        g = p4 * np.where(hot, .5, np.where(ah, u, 1)); g = pd.Series(g, p4.index); b = g + .5 * z
        print(f"up {u} on AR>{s}, half on turb: IS {sr(g[I]):.2f} OOS {sr(g[O]):.2f} | + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
# round 35: turbulence universe variants, q .9 / gate .5 fixed from round 33; pick on IS
def turb(tk):
    x = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2018-01-01' and ticker in {tuple(tk)}", connection)
    r = x.pivot(index="date", columns="ticker", values="close").pipe(lambda c: c.set_axis(pd.to_datetime(c.index))).pct_change(fill_method=None).dropna()
    tt = pd.Series({d: (lambda v, h: float((v - h.mean()) @ np.linalg.pinv(h.cov()) @ (v - h.mean())))(r.iloc[i], r.iloc[i - 252:i]) for i, d in enumerate(r.index) if i >= 252})
    return list(r.columns), (tt > tt.rolling(252, min_periods=126).quantile(.9)).shift(1).reindex(p4.index).fillna(False).astype(bool)
for name, tk in (("sectors only", E[:9]), ("cross-asset", ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "HYG", "GLD", "USO", "UUP"]), ("round 33", E)):
    cols, m = turb(tk)
    g = p4.where(~m, p4 * .5); b = g + .5 * z
    print(f"{name:12} {len(cols)} ETFs, {m.mean():.0%} days, hot-day S IS {sr(p4[I][m[I]]):.2f} OOS {sr(p4[O][m[O]]):.2f} | gated IS {sr(g[I]):.2f} OOS {sr(g[O]):.2f} | + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
