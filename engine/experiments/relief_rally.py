"""User 2026-12-18: the Nasdaq rallied +7.7% in 3 sessions (Dec 16-18) after a 6%+ December drop, with the 10y rising.
Can we tell which sharp relief rallies hold and which fail (like March / August 2022)?
Event: Nasdaq 3-session gain >= 5% that starts >= 10% below its 252-session high, first in 20 sessions, 1985+.
Entry at the close of the 3rd rally day. Outcomes at 3 / 10 / 40 sessions: up vs entry, and retest = a close below the
pre-rally low within 40 sessions. Splits by layer (under 200d, 10y rising, VIX, depth, rally size), logit on halves.
  deck-stack exec backend -- env PYTHONPATH=.pylib python -W ignore -m engine.experiments.relief_rally"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
import yfinance as yf
from engine import data
from engine.themes import H, prices

px = prices()
n = px["Nasdaq"].dropna()
tnx = data._cached("gpr/tnx", lambda: yf.download("^TNX", start="1985-01-01", auto_adjust=True, progress=False)[
    ["Close"]].droplevel(1, axis=1))["Close"].dropna().reindex(n.index, method="ffill")
vix = data._cached("gpr/vix", lambda: yf.download("^VIX", start="1990-01-01", auto_adjust=True, progress=False)[
    ["Close"]].droplevel(1, axis=1))["Close"].dropna().reindex(n.index, method="ffill")
dd = n / n.rolling(252, min_periods=60).max() - 1
r3 = n.pct_change(3)
low20 = n.rolling(20).min()
def row(i):
    f = n.iloc[i:i + 41]
    return dict(date=n.index[i], rally=r3.iloc[i] * 100, depth=dd.iloc[i - 3] * 100,
                under200=n.iloc[i] < n.iloc[i - 199:i + 1].mean(), rates_up=tnx.diff(126).iloc[i] > .75,
                tnx126=tnx.diff(126).iloc[i], vix=vix.iloc[i], vix_drop=(vix.iloc[i] / vix.iloc[i - 3] - 1) * 100,
                **{f"up{h}": (n.iloc[i + h] > n.iloc[i]) if i + h < len(n) else np.nan for h in H},
                **{f"ret{h}": (n.iloc[i + h] / n.iloc[i] - 1) * 100 if i + h < len(n) else np.nan for h in H},
                retest=(f.iloc[1:].min() < low20.iloc[i]) if i + 40 < len(n) else np.nan)


rows, last = [], None
for i in np.flatnonzero((r3 >= .05) & (dd.shift(3) <= -.10)):
    if last is not None and i - last <= 20:
        continue
    last = i
    rows.append(row(i))
e = pd.DataFrame(rows).set_index("date")
done = e.dropna(subset=["up40"])
pd.set_option("display.width", 250)
out = ["up3", "up10", "up40", "ret10", "ret40", "retest"]
print(f"## {len(e)} relief rallies ({len(done)} with 40 sessions); all Nasdaq days up3/10/40 "
      + "/".join(f"{(n.shift(-h) > n).mean() * 100:.0f}" for h in H) + "%")
summ = lambda d: pd.Series({"n": len(d), **{c: d[c].astype(float).mean() * (1 if c.startswith("ret") and "test" not in c else 100) for c in out}})
splits = {"all": done.index == done.index,
          "under 200d": done.under200.astype(bool), "over 200d": ~done.under200.astype(bool),
          "10y +0.75 in 6m": done.rates_up.astype(bool), "10y not rising": ~done.rates_up.astype(bool),
          "under 200d & 10y rising": (done.under200 & done.rates_up).astype(bool),
          "VIX >= 30": done.vix >= 30, "VIX < 30": done.vix < 30,
          "depth <= -20%": done.depth <= -20, "depth -10..-20%": done.depth > -20,
          "rally >= 8%": done.rally >= 8, "rally 5-8%": done.rally < 8,
          "1985-2005": done.index <= "2005", "2006+": done.index > "2005"}
print("% (ret = mean %), retest = close below the pre-rally 20d low within 40 sessions\n",
      pd.DataFrame({k: summ(done[m]) for k, m in splits.items()}).T.round(1).to_string())
X = ["under200", "rates_up", "depth", "rally", "vix"]  # vix 1990+
print("\n## Logit, coefficient (t) full / 1985-2005 / 2006+")
for y in ("up10", "up40", "retest"):
    res = []
    for d in (done, done[:"2005"], done["2006":]):
        d = d.dropna(subset=X)
        try:
            m = sm.Logit(d[y].astype(float), sm.add_constant(d[X].astype(float))).fit(disp=0)
            res.append({x: f"{m.params[x]:+.2f} ({m.tvalues[x]:+.1f})" for x in X})
        except Exception as ex:
            res.append({x: str(ex)[:12] for x in X})
    print(y, pd.DataFrame(res, index=["full", "1985-05", "2006+"]).to_string(), sep="\n")
print("\n## Rallies under 200d with the 10y rising (the 2022 / today shape)\n",
      e[(e.under200 & e.rates_up).astype(bool)].round(1).to_string())
print("\n## Last two events and today (3-day rally ending today, no cooldown)\n",
      pd.concat([e.tail(2), pd.DataFrame([row(len(n) - 1)]).set_index("date")]).round(1).T.to_string())
