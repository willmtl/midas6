"""Fear and breadth signals for the put delta / pullback10 (RESEARCH_LOG TODO 2026-12-21 untested ideas, item 5), 2020-03..2026.
Sources reachable here: breadth = % of the point-in-time top-100 (swing_scanner.pit_top, DB candles, delisted names included)
above their 50d / 200d SMA; Yahoo ^VIX / ^VIX3M (term ratio), ^VVIX, ^SKEW. Not reachable: CBOE equity put/call (free file ends
2019-10), AAII (403), NAAIM (no file link). Signals known at the close d: level extremes (expanding 20/80% quantiles of the past
only, from 2015) and 1-day / 5-day changes. Targets on QQQ: next 5-session return, and the worst low of the next 5 sessions vs
the close (put risk: P(drop > 3%)). Pass = same sign and |t| > 2 in both halves (2020-03..2023-06 | 2023-07+) and BH q < 0.10.
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app python fear_breadth_signals.py"""
import os
import numpy as np
import pandas as pd
import yfinance as yf
from swing_scanner import pit_top

top = pit_top(100)                                  # sets up Django
from core.models import Candle
names = sorted(set().union(*top.values()))
C = pd.DataFrame(list(Candle.objects.filter(ticker__in=names + ["QQQ"], interval="1d", date__gte="2014-01-01")
                      .values_list("ticker", "date", "low", "close")), columns=["t", "d", "l", "c"])
C["d"] = pd.to_datetime(C.d)
px = C.pivot(index="d", columns="t", values="c").astype(float).sort_index()
q, ql = px.pop("QQQ"), C[C.t == "QQQ"].set_index("d").l.astype(float).sort_index()
members = pd.DataFrame(False, px.index, px.columns)
for y, s in top.items():
    members.loc[members.index.year == y, [t for t in s if t in members.columns]] = True
F = pd.DataFrame(index=px.index)
for n in (50, 200):
    above = (px > px.rolling(n, min_periods=n).mean()) & members & px.notna()
    F[f"breadth{n}"] = 100 * above.sum(1) / (members & px.rolling(n, min_periods=n).mean().notna()).sum(1)
y = yf.download(["^VIX", "^VIX3M", "^VVIX", "^SKEW"], start="2014-01-01", auto_adjust=False, progress=False)["Close"]
y.index = y.index.tz_localize(None)
y = y.reindex(F.index).ffill().shift(1)   # CBOE indices settle ~16:15 (SKEW later): only the prior session is known at the 16:00 close
F["vix_term"], F["vvix"], F["skew"], F["vix"] = y["^VIX"] / y["^VIX3M"], y["^VVIX"], y["^SKEW"], y["^VIX"]

fwd5 = (q.shift(-5) / q - 1) * 100
low5 = (pd.concat([ql.shift(-k) for k in range(1, 6)], axis=1).min(1) / q - 1) * 100
T = {"next 5d ret": fwd5, "next 5d worst low": low5, "P(low5 < -3%)": (low5 < -3).astype(float).where(low5.notna())}
sig = {}
for k in F:
    s = F[k]
    lo, hi = s.expanding(250).quantile(0.2), s.expanding(250).quantile(0.8)
    sig[f"{k} low"], sig[f"{k} high"] = s < lo, s > hi
    for n in (1, 5):
        ch = s.diff(n)
        sig[f"{k} {n}d rise"], sig[f"{k} {n}d fall"] = ch > ch.expanding(250).quantile(0.8), ch < ch.expanding(250).quantile(0.2)
sig = pd.DataFrame(sig)["2020-03-01":]

def tstat(a, b):
    a, b = a.dropna(), b.dropna()   # targets are 5-session windows sampled daily (overlap): deflate t by sqrt(5)
    return (a.mean() - b.mean(), (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b)) / np.sqrt(5), len(a)) if len(a) > 10 else (np.nan, np.nan, len(a))

H1, H2 = slice("2020-03-01", "2023-06-30"), slice("2023-07-01", None)
rows = []
for k in sig:
    for tn, tv in T.items():
        on = sig[k].fillna(False)
        r = [k, tn]
        for h in (H1, H2, slice(None)):
            o, x = on[h], tv.reindex(on.index)[h]
            e, t, n = tstat(x[o], x[~o]); r += [e, t, n]
        rows.append(r)
R = pd.DataFrame(rows, columns=["signal", "target", "h1", "t1", "n1", "h2", "t2", "n2", "all", "t", "n"])
from statistics import NormalDist
R["p"] = [2 * (1 - NormalDist().cdf(abs(x))) for x in R.t]
R = R.sort_values("p")
R["bh"] = (R.p * len(R) / np.arange(1, len(R) + 1))[::-1].cummin()[::-1].clip(upper=1)
R["pass"] = (R.t1.abs() > 2) & (R.t2.abs() > 2) & (np.sign(R.t1) == np.sign(R.t2)) & (R.bh < 0.10)
out = [f"sessions {len(sig)}, tests {len(R)}, pass {int(R['pass'].sum())}; single-half |t|>2: h1 {(R.t1.abs() > 2).sum()}, h2 {(R.t2.abs() > 2).sum()} "
       f"(chance ~{0.046 * len(R):.0f} each); both halves same sign |t|>2 before BH: {((R.t1.abs() > 2) & (R.t2.abs() > 2) & (np.sign(R.t1) == np.sign(R.t2))).sum()}",
       "effect = on minus off (pts of %; for P(low5) a probability difference)", R.head(25).round(3).to_string(index=False)]
# tails, not means (HARD RULE): next-5d return quantiles on and off for each passing signal
for _, r in R[R["pass"]].iterrows():
    on = sig[r.signal].fillna(False); x = T[r.target].reindex(on.index)
    for lab, h in (("2020-23", H1), ("2023-07+", H2)):
        a, b = x[h][on[h]].dropna(), x[h][~on[h]].dropna()
        out.append(f"  {r.signal} / {r.target} {lab}: on n {len(a)} q10/50/90 {a.quantile([.1, .5, .9]).round(2).tolist()} | off {b.quantile([.1, .5, .9]).round(2).tolist()}")
print("\n".join(out))
_tmp = str("/app/engine/reports/fear_breadth_signals.md") + ".tmp"
open(_tmp, "w").write(__doc__ + "\n```\n" + "\n".join(out) + "\n```\n")
os.replace(_tmp, "/app/engine/reports/fear_breadth_signals.md")
