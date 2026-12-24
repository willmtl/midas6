"""User 2026-12-19: fit the risk meter to the crashes. Day label = QQQ falls 10%+ from that close within 40 sessions.
Meter variants: early thresholds x s (s < 1 = more sensitive), active window W sessions, zone = W-window family count >= L.
Score per variant: TPR (crash-ahead days in zone), FPR (other days in zone), J = TPR - FPR, P(crash ahead | zone) vs base,
and episode recall (QQQ drawdowns of 15%+: zone on between the peak and the -10% close). Pick on 1999-2012, judge 2013+.
  deck-stack exec backend -- env PYTHONPATH=.pylib python -W ignore -m engine.experiments.crash_meter"""
import os
from pathlib import Path
import pandas as pd
from engine.experiments.risk_meter import chart, dxy, hy, jpy, odds, oil, tnx, vix, vj, yc
from engine.themes import first

q = yc("QQQ", "1999-01-01")
fwd = q[::-1].rolling(40, min_periods=40).min()[::-1].shift(-1) / q - 1  # worst close in the next 40 sessions (full window: the last 40 days are unlabelled)
y = (fwd <= -.10)[fwd.notna()]
peak = q.rolling(250, min_periods=1).max()  # 1-year high, so 2000-02 and 2008 count as separate episodes
eps = []  # (peak date, first -10% close) of each 15%+ drawdown
dd, top, t10, deep = q / peak - 1, None, None, False
for d, v in dd.items():
    if v == 0 or (deep and top is not None and (d - top).days > 750):
        if deep: eps.append((top, t10))
        top, t10, deep = d, None, False
    elif v <= -.10 and t10 is None: t10 = d
    if v <= -.15: deep = True
if deep: eps.append((top, t10))


def onsets(s):
    early = {"credit": hy.pct_change(20) <= -.025 * s, "yen": (jpy.pct_change(10) <= -.02 * s) & (vj >= 20),
             "VIX": vix.pct_change() >= .25 * s, "dollar": dxy.pct_change(20) >= .02 * s, "yield": tnx.diff(20) >= .25 * s,
             "oil": oil.pct_change(20) >= .125 * s}  # war news (GPR) out: one-of-a-kind
    return pd.DataFrame({k: pd.Series(1, first(e.shift(1))).reindex(q.index, fill_value=0) for k, e in early.items()}).fillna(0)


def score(z, a, b):
    zz, yy = z[a:b].reindex(y[a:b].index), y[a:b]
    rec = [bool(z[p_:t].any()) for p_, t in eps if a <= str(p_.year) <= b]
    return {"TPR": zz[yy].mean() * 100, "FPR": zz[~yy].mean() * 100, "J": (zz[yy].mean() - zz[~yy].mean()) * 100,
            "P crash | zone": yy[zz].mean() * 100, "base": yy.mean() * 100, "zone time %": zz.mean() * 100,
            "episodes hit": f"{sum(rec)}/{len(rec)}"}


IS, OOS = ("1999", "2012"), ("2013", "2026")
rows, hits = {}, {}
for s in (.5, .75, 1, 1.5):
    h = onsets(s)
    hits[s] = h
    for W in (10, 20, 40, 60):
        k = h.rolling(W, min_periods=1).max().sum(axis=1)
        for L in (1, 2, 3):
            z = k >= L
            rows[(s, W, L)] = {**{f"IS {c}": v for c, v in score(z, *IS).items()}, **{f"OOS {c}": v for c, v in score(z, *OOS).items()}}
r = pd.DataFrame(rows).T
r.index.names = ["s", "W", "L"]
pd.set_option("display.width", 250)
print("15%+ QQQ drawdowns (peak, first -10% close):", [(str(a.date()), str(b.date()) if b is not None else "-") for a, b in eps])
num = [c for c in r if "episodes" not in c]
r[num] = r[num].astype(float).round(1)
print(r.sort_values("IS J", ascending=False).head(12).to_string())
cur = r.loc[(1, 20, 2)]
best = r["IS J"].astype(float).idxmax()
print("\ncurrent meter (s 1, W 20, L 2):\n", cur.to_string(), "\nbest IS", best, ":\n", r.loc[best].to_string())
s, W, L = best
svg, lvl, act = chart(q, hit=hits[s], W=W, ODDS=odds(q))
out = Path(__file__).parents[1] / "reports" / "crash_meter.html"
shade = "".join(f"<li>{a:%Y-%m-%d} peak, -10% on {b:%Y-%m-%d}</li>" for a, b in eps if b is not None)
_tmp = out.with_name(out.name + ".tmp")
_tmp.write_text(f"""<html><head><meta charset="utf-8"><title>Crash meter</title><style>body{{font-family:sans-serif;margin:20px}}
table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:3px 8px;text-align:right}}</style></head><body>
<h2>Risk meter vs QQQ crashes, best in-sample variant s {s}, W {W}, L {L} (current meter: s 1, W 20, L 2)</h2>
<p>Crash-ahead day = QQQ falls 10%+ within 40 sessions. Picked on 1999-2012, judged on 2013+.</p>{svg}
<h3>Top 12 variants by in-sample J</h3>{r.sort_values("IS J", ascending=False).head(12).to_html()}
<h3>15%+ drawdowns</h3><ul>{shade}</ul></body></html>""")
os.replace(_tmp, out)
print("->", out)

# User: families are not equally important. Weight each family's W-window flag with a logit fit on 1999-2012, judge 2013+
# by AUC (rank of crash-ahead days vs other days) against the equal-weight count.
import numpy as np
import statsmodels.api as sm


def auc(sc, yy):
    r = sc.rank()
    n1 = yy.sum()
    return (r[yy].sum() - n1 * (n1 + 1) / 2) / (n1 * (~yy).sum())


for s_, W_ in ((1, 20), (1, 40), (1.5, 60)):
    X_ = hits[s_].rolling(W_, min_periods=1).max().reindex(y.index)
    fit = sm.Logit(y[:IS[1]].astype(float), sm.add_constant(X_[:IS[1]])).fit(disp=0)
    sc = (X_ * fit.params.drop("const")).sum(axis=1)
    print(f"\nweights s {s_} W {W_} (log-odds, t):", {k: f"{fit.params[k]:+.2f} ({fit.tvalues[k]:+.1f})" for k in X_})
    for lab, a, b in (("IS", *IS), ("OOS", *OOS)):
        print(f"  {lab} AUC weighted {auc(sc[a:b], y[a:b]):.3f} vs count {auc(X_.sum(axis=1)[a:b], y[a:b]):.3f}"
              f" | top 20% score: P crash {y[a:b][sc[a:b] >= sc[:IS[1]].quantile(.8)].mean() * 100:.1f} vs base {y[a:b].mean() * 100:.1f}")
    fo = sm.Logit(y[OOS[0]:].astype(float), sm.add_constant(X_[OOS[0]:])).fit(disp=0)
    print("  OOS-fitted weights:", {k: f"{fo.params[k]:+.2f}" for k in X_})
