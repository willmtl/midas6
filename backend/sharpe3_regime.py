"""Sharpe-3 round 37: hidden Markov regime gate, volatility change-point gate and inverse-vol risk budget on the turbulence-gated p4 + .5 EY.
HMM = 2-state Gaussian on QQQ daily returns, fit by EM on 2005-2019 only (before IS), then forward-filtered (no look-ahead), applied the next day.
Change-point = one-sided CUSUM on standardized log squared QQQ returns (trailing 252d), flag while S > h."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
pdf = lambda x, m, s: np.exp(-.5 * ((x - m) / s) ** 2) / (s * (2 * np.pi) ** .5)
E = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "TLT", "GLD"]
px = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2018-01-01' and ticker in {tuple(E)}", connection)
R = px.pivot(index="date", columns="ticker", values="close").pipe(lambda c: c.set_axis(pd.to_datetime(c.index))).pct_change(fill_method=None).dropna()
t = pd.Series({d: (lambda x, h: float((x - h.mean()) @ np.linalg.pinv(h.cov()) @ (x - h.mean())))(R.iloc[i], R.iloc[i - 252:i]) for i, d in enumerate(R.index) if i >= 252})
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
sr = lambda x: x.mean() / x.std() * 252 ** .5
nb = lambda x: sr(x.drop(x.nlargest(10).index))
I, O = slice("2020-03-03", "2022"), slice("2023", None)
hot = (t > t.rolling(252, min_periods=126).quantile(.9)).shift(1).reindex(p4.index).fillna(False).astype(bool)
ey = pd.read_csv("_eq_factor.csv", index_col=0, parse_dates=True)["earnings yield"].reindex(p4.index).fillna(0)
z = ey * .1 / (ey[I].std() * 252 ** .5)
g = p4.where(~hot, p4 * .5)
q = pd.read_sql("select date, close from core_candle where ticker = 'QQQ' and date >= '2005-01-01' order by date", connection, index_col="date", parse_dates=["date"]).close.pct_change().dropna()


def filt(r, mu, sd, A, p0=(.5, .5)):
    """forward filter: P(state | returns up to t)"""
    a, out = np.array(p0), []
    for x in r:
        a = (a @ A) * pdf(x, mu, sd)
        a /= a.sum()
        out.append(a)
    return np.array(out)


r = q[:"2019"].values
mu, sd, A = np.array([.001, -.001]), np.array([.008, .025]), np.array([[.98, .02], [.05, .95]])
for _ in range(100):  # Baum-Welch
    al = filt(r, mu, sd, A)
    b, be = np.ones(2), []
    for x in r[::-1]:
        be.append(b)
        b = A @ (pdf(x, mu, sd) * b)
        b /= b.sum()
    be = np.array(be[::-1])
    ga = al * be
    ga /= ga.sum(1, keepdims=True)
    e = pdf(r[1:, None], mu, sd)
    xi = al[:-1, :, None] * A[None] * (e * be[1:])[:, None, :]
    xi /= xi.sum((1, 2), keepdims=True)
    A = xi.sum(0) / xi.sum(0).sum(1, keepdims=True)
    mu = (ga * r[:, None]).sum(0) / ga.sum(0)
    sd = np.sqrt((ga * (r[:, None] - mu) ** 2).sum(0) / ga.sum(0))
hi = int(np.argmax(sd))
print(f"HMM fit 2005-2019: mu {np.round(mu * 252, 2)} vol {np.round(sd * 252 ** .5, 2)} stay {np.round(np.diag(A), 3)}")
ph = pd.Series(filt(q.values, mu, sd, A)[:, hi], q.index).shift(1).reindex(p4.index)
lv = np.log(q ** 2 + 1e-8)
zs = ((lv - lv.rolling(252).mean()) / lv.rolling(252).std()).reindex(p4.index)

rows = [("p4", p4), ("turbulence-gated p4", g)]
for th in (.5, .8):
    m = ph > th
    print(f"HMM p>{th}: share of days IS {m[I].mean():.2f} OOS {m[O].mean():.2f}; p4 on those days IS {sr(p4[I][m[I]]):.2f} OOS {sr(p4[O][m[O]]):.2f}")
    rows += [(f"HMM gate p>{th}", p4.where(~m, p4 * .5)), (f"turb + HMM p>{th}", p4.where(~(m | hot), p4 * .5))]
for k, h in ((.5, 4), (.5, 8), (1, 4)):
    S, s = [], 0.0
    for v in zs.fillna(0):
        s = max(0, s + v - k)
        S.append(s)
    m = (pd.Series(S, p4.index) > h).shift(1).fillna(False).astype(bool)
    print(f"CUSUM k{k} h{h}: share IS {m[I].mean():.2f} OOS {m[O].mean():.2f}; p4 on flagged IS {sr(p4[I][m[I]]):.2f} OOS {sr(p4[O][m[O]]):.2f}")
    rows += [(f"CUSUM k{k} h{h}", p4.where(~m, p4 * .5)), (f"turb + CUSUM k{k} h{h}", p4.where(~(m | hot), p4 * .5))]
for name, x in rows:
    b = x + .5 * z
    print(f"{name:24} alone IS {sr(x[I]):.2f} OOS {sr(x[O]):.2f} | + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
# risk budget: weights on gated p4 and EY inversely proportional to trailing vol (equal risk), vs fixed .5
for L in (63, 126):
    vg, vz = g.rolling(L).std().shift(1), z.rolling(L).std().shift(1)
    for c in (.5, 1):
        b = g + c * z * (vg / vz) / (vg / vz)[I].mean()
        print(f"inverse-vol EY weight L{L} c{c}: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
