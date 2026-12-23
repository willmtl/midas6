"""QQQ vs SPY divergence, wider search (follow-up to discrepancy_signals.py, where nothing predicted the QQQ-SPY spread).
Yahoo daily 2004+ (more episodes than the DB's 2017+). Target: the beta-adjusted residual of QQQ on SPY (252d beta, lagged)
summed over the next 10 / 20 sessions, signed (+ = QQQ beats), its size, and the opposite-sign event (QQQ and SPY move opposite
ways over the next 10 sessions with |gap| > 1.5%). Signals known at the close d, quantiles expanding over the past only (from 2006):
  trend    spread momentum 20/60/120d top/bottom 20%, log(QQQ/SPY) above its 50d / 200d SMA, 10d/20d residual z > 2 / < -2
  semis    SMH residual on QQQ, 10d z > 2 / < -2 (semis leading tech)
  macro    10y yield (^TNX) 20d change, dollar (DX-Y.NYB) 20d change, credit HYG/IEF 20d change (2008+): top/bottom 20%
  vol      VXN - VIX 5d change top/bottom 20%, VIX level top 20% (regime)
  gaps     5d sum of the overnight gap spread (QQQ open/prev close - SPY's), top/bottom 20%
  concen   QQQ - QQEW 60d gap top/bottom 20% (2007+)
  calendar earnings season: sessions 15..40 calendar days after a quarter end
Stats: on minus off by OLS with Newey-West errors (lag = horizon); halves 2006..2015 | 2016+; pass = same sign, |t| > 2 in both
halves, BH q < 0.10. Intraday rows (4h bars, 2021-08+): halves 2022-08..2024-06 | 2024-07+. Tails of passers. Episodes: 20d residual z first crosses 2.5; precision of each passing signal's onsets.
  cd backend && deck-stack exec backend -- python qqq_spy_divergence.py"""
import os
import numpy as np
import pandas as pd
import yfinance as yf
from statistics import NormalDist

T = ["QQQ", "SPY", "QQEW", "SMH", "HYG", "IEF", "^TNX", "DX-Y.NYB", "^VIX", "^VXN"]
D = yf.download(T, start="2003-01-01", auto_adjust=True, progress=False)
D.index = D.index.tz_localize(None)
c, o = D["Close"].dropna(subset=["QQQ", "SPY"]), D["Open"].dropna(subset=["QQQ", "SPY"])
c = c.ffill(limit=3)

def ols_hac(y, X, L):
    """OLS coefficients and Newey-West t-stats with lag L."""
    X = np.column_stack([np.ones(len(y))] + ([X] if X is not None else []))
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    g = X * (y - X @ b)[:, None]
    S = g.T @ g
    for l in range(1, L + 1):
        G = g[l:].T @ g[:-l]
        S += (1 - l / (L + 1)) * (G + G.T)
    return b, b / np.sqrt(np.diag(XtXi @ S @ XtXi))

def resid(r, rb):
    m = lambda a: a.rolling(252).mean()
    beta = ((m(r * rb) - m(r) * m(rb)) / (m(rb * rb) - m(rb) ** 2)).shift(1)
    e = r - beta * rb
    return beta, e, e.rolling(60).std()

fwd = lambda r, h: r[::-1].rolling(h).sum()[::-1].shift(-1)
r = np.log(c).diff()
beta, e, sd = resid(r.QQQ, r.SPY)
_, es, sds = resid(r.SMH, r.QQQ)
tg = {}
for h in (10, 20):
    tg[f"next{h} resid"] = (fwd(r.QQQ, h) - beta * fwd(r.SPY, h)) * 100
tg["|next10 resid|"] = tg["next10 resid"].abs()
fq, fs = fwd(r.QQQ, 10), fwd(r.SPY, 10)
tg["opposite sign >1.5%"] = ((np.sign(fq) != np.sign(fs)) & ((fq - fs).abs() > 0.015)).astype(float).where(fq.notna())

hi = lambda s: s > s.expanding(750).quantile(0.8)
lo = lambda s: s < s.expanding(750).quantile(0.2)
spread = np.log(c.QQQ / c.SPY)
gap = np.log(o.QQQ / c.QQQ.shift(1)) - np.log(o.SPY / c.SPY.shift(1))
S = {}
for n in (20, 60, 120):
    S[f"trend mom{n} top"], S[f"trend mom{n} bottom"] = hi(spread.diff(n)), lo(spread.diff(n))
for n in (50, 200):
    S[f"trend ratio > sma{n}"] = spread > spread.rolling(n).mean()
for n in (10, 20):
    z = e.rolling(n).sum() / (sd * np.sqrt(n))
    S[f"trend resid{n} z>2"], S[f"trend resid{n} z<-2"] = z > 2, z < -2
zs = es.rolling(10).sum() / (sds * np.sqrt(10))
S["semis SMH/QQQ z>2"], S["semis SMH/QQQ z<-2"] = zs > 2, zs < -2
for k, s in {"macro TNX": c["^TNX"].diff(20), "macro dollar": np.log(c["DX-Y.NYB"]).diff(20),
             "macro credit HYG/IEF": np.log(c.HYG / c.IEF).diff(20), "vol VXN-VIX 5d": (c["^VXN"] - c["^VIX"]).diff(5),
             "gaps overnight 5d": gap.rolling(5).sum(), "concen QQQ-QQEW 60d": np.log(c.QQQ / c.QQEW).diff(60)}.items():
    S[f"{k} top"], S[f"{k} bottom"] = hi(s), lo(s)
S["vol VIX top"] = hi(c["^VIX"])
qe = c.index.to_period("Q").start_time - pd.Timedelta(days=1)     # previous quarter end
S["calendar earnings season"] = pd.Series(((c.index - qe).days >= 15) & ((c.index - qe).days <= 40), c.index)
# intraday (4h bars 2021-08+, TradingView: a morning and an afternoon bar per session): where does the spread move within the day
ID = os.environ.get("INTRA_DIR", "/app/.data/intraday/4h")
bars = {t: pd.read_parquet(f"{ID}/{t}.parquet") for t in ("QQQ", "SPY")}
for t, b in bars.items():
    b.index = pd.to_datetime(b.index).tz_convert("America/New_York")
    b["ret"] = np.log(b.Close / b.Open)
    b["day"], b["pm"] = b.index.tz_localize(None).normalize(), b.index.hour >= 12
part = lambda t, pm: bars[t][bars[t].pm == pm].groupby("day").ret.sum().reindex(c.index)
vol = lambda t: bars[t].groupby("day").Volume.sum().reindex(c.index)
hi_i = lambda x: x > x.expanding(250).quantile(0.8)
lo_i = lambda x: x < x.expanding(250).quantile(0.2)
for nm, pm in (("am", False), ("pm", True)):
    x = (part("QQQ", pm) - beta * part("SPY", pm)).rolling(5).sum()
    S[f"intraday {nm} resid 5d top"], S[f"intraday {nm} resid 5d bottom"] = hi_i(x), lo_i(x)
x = np.log(vol("QQQ") * c.QQQ / (vol("SPY") * c.SPY)).rolling(5).mean()      # dollar-volume share
x = x - x.rolling(60).mean()
S["intraday QQQ/SPY dollar volume 5d top"], S["intraday QQQ/SPY dollar volume 5d bottom"] = hi_i(x), lo_i(x)
S = pd.DataFrame(S).astype(bool)
# combo of this run's passers (chosen in-sample: read its halves with that in mind)
S["combo >=2 of VIX top, mom120 top, overnight 5d bottom"] = (S["vol VIX top"].astype(int) + S["trend mom120 top"] + S["gaps overnight 5d bottom"]) >= 2

H1, H2, ALL = slice("2006-01-01", "2015-12-31"), slice("2016-01-01", None), slice("2006-01-01", None)
I1, I2, IALL = slice("2022-08-01", "2024-06-30"), slice("2024-07-01", None), slice("2022-08-01", None)   # intraday: 250-session warm-up
rows = []
for k in S:
    for tn, tv in tg.items():
        L = 20 if "20" in tn else 10
        row = [k, tn]
        for h in ((I1, I2, IALL) if k.startswith("intraday") else (H1, H2, ALL)):
            d = pd.DataFrame({"y": tv[h], "on": S[k][h].astype(float)}).dropna()
            if d.on.sum() < 10 or (1 - d.on).sum() < 10:
                row += [np.nan] * 3
                continue
            b, t = ols_hac(d.y.values, d.on.values, L)
            row += [b[1], t[1], int(d.on.sum())]
        rows.append(row)
R = pd.DataFrame(rows, columns=["signal", "target", "h1", "t1", "n1", "h2", "t2", "n2", "all", "t", "n"]).dropna(subset=["t"])
R["p"] = [2 * (1 - NormalDist().cdf(abs(x))) for x in R.t]
R = R.sort_values("p")
R["bh"] = (R.p * len(R) / np.arange(1, len(R) + 1))[::-1].cummin()[::-1].clip(upper=1)
R["pass"] = (R.t1.abs() > 2) & (R.t2.abs() > 2) & (np.sign(R.t1) == np.sign(R.t2)) & (R.bh < 0.10)
out = [f"sessions {len(S[ALL])}, tests {len(R)}, pass {int(R['pass'].sum())}; effect = on minus off (residual in %, event as share)",
       R.head(30).round(3).to_string(index=False)]

out.append("\nTails for passing signals: q10 / q50 / q90 on | off, mean on, mean on without its top 5%")
for _, x in R[R["pass"]].iterrows():
    a, b = tg[x.target][ALL][S[x.signal][ALL]].dropna(), tg[x.target][ALL][~S[x.signal][ALL]].dropna()
    out.append(f"{x.signal:30s} {x.target:22s} on {a.quantile(.1):6.2f} {a.median():6.2f} {a.quantile(.9):6.2f} | off "
               f"{b.quantile(.1):6.2f} {b.median():6.2f} {b.quantile(.9):6.2f}  mean {a.mean():6.2f}  trim {a[a < a.quantile(.95)].mean():6.2f}")

# episodes: 20d residual z first crosses 2.5 (none in the prior 20); for each passing signal: onsets, precision, pre-flag share
z20 = (e.rolling(20).sum() / (sd * np.sqrt(20)))[ALL]
ep = (z20.abs() > 2.5) & ~(z20.abs() > 2.5).shift(1).rolling(20, min_periods=1).max().fillna(0).astype(bool)
out.append(f"\nEpisodes (20d residual |z| > 2.5 onsets) 2006+: {int(ep.sum())}, QQQ up {int((ep & (z20 > 0)).sum())}")
for k in R[R["pass"]].signal.unique():
    a = S[k][ALL]
    on = a & ~a.shift(1, fill_value=False)
    hits = [bool(ep.iloc[i + 1:i + 21].any()) for i in np.flatnonzero(on.values)]
    pre = [bool(a.iloc[max(0, i - 20):i].any()) for i in np.flatnonzero(ep.values)]
    out.append(f"{k:30s} onsets {int(on.sum()):4d}  precision (episode within 20) {np.mean(hits):5.1%}  "
               f"episodes pre-flagged {np.mean(pre):5.1%}  base rate of an episode in any 20 {ep.rolling(20).max().shift(-20).mean():5.1%}")
last = S.index[-1]
out.append(f"\nNow ({last.date()}): on = " + ", ".join(k for k in S if S[k].iloc[-1]) +
           f"; 10d resid z {(e.rolling(10).sum() / (sd * np.sqrt(10))).iloc[-1]:+.2f}, 20d {z20.iloc[-1]:+.2f}")
print("\n".join(out))
_tmp = "/app/engine/reports/qqq_spy_divergence.md.tmp"
open(_tmp, "w").write(__doc__ + "\n```\n" + "\n".join(out) + "\n```\n")
os.replace(_tmp, "/app/engine/reports/qqq_spy_divergence.md")
