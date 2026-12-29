"""Usage: stack_addon.py YAHOO_DIR MIDAS6_DIR -- scale the saved live-stack returns by the previous day's range state of QQQ (rest in T-bills).
Weight for day t+1 is set from day t's close. 0.02% of the changed weight as cost (optimistic for option legs)."""
import sys, json, numpy as np, pandas as pd
from pathlib import Path
Y, M = map(Path, sys.argv[1:3])
def load(s):
    r = json.load(open(Y / f"a_{s}.json"))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    i = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    return pd.DataFrame({k: q[k] for k in ("high", "low", "close")}, index=i).dropna()[lambda x: ~x.index.duplicated()]
q = load("QQQ"); s = pd.read_csv(M / "backend/_stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"].pct_change().dropna()
f = (load("IRX").close / 25200).reindex(s.index, method="ffill")
st = {"below": q.close < q.low.shift(1), "above": q.close > q.high.shift(1)}; st["inside"] = ~(st["below"] | st["above"]); W = {"tune 2020-22": slice(None, "2022"), "held 2023-26": slice("2023", None)}
def score(r):
    o = []
    for w in W.values():
        x = r[w]; e = (1 + x).cumprod(); o += [100 * (e.iloc[-1] ** (252 / len(x)) - 1), x.mean() / x.std() * 252 ** .5, 100 * (e / e.cummax().clip(lower=1) - 1).min()]
    return o
def run(sig, w):
    p = pd.Series(np.where(sig, w, 1.), sig.index); return p * s + (1 - p) * f - .0002 * p.diff().abs().fillna(0)
R = {"plain stack": score(s)}; rng = np.random.default_rng(0)
for k, m in st.items():
    g = m.shift(1).reindex(s.index).astype(bool)
    print(f"stack's average next day after {k}: " + ", ".join(f"{n} {1e4*s[w][g[w]].mean():.1f}bp (Sharpe {s[w][g[w]].mean()/s[w][g[w]].std()*252**.5:.2f}, n {int(g[w].sum())})" for n, w in W.items()))
    for w in (0., .5): R[f"{w:.0%} invested after {k}"] = score(run(g, w))
print(pd.DataFrame(R, index=[f"{w} {n}" for w in W for n in ("CAGR", "Sharpe", "DD")]).T.round(2).to_string())
