# Sharpe 2.5 on the live wheel stack alone (no other books): exposure rules on the stack's daily equity, idle cash in BIL
# shortcut: exposure cut is applied to the daily return (splice); a real cut means closing/shrinking option positions
import numpy as np, pandas as pd, yfinance as yf

E = pd.read_csv("/app/engine/.cache/stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"]
r = E.pct_change().dropna()
X = yf.download(["QQQ", "BIL", "^VIX", "^VIX3M", "^VIX9D"], start="2019-01-01", progress=False, auto_adjust=True).Close.ffill()
X.index = X.index.tz_localize(None)
X = X.reindex(r.index, method="ffill")
bil = X.BIL.pct_change().fillna(0)
q = X.QQQ.pct_change()


def row(nm, x):
    out = []
    for sl in (slice(None), slice(None, "2023-12-31"), slice("2024-01-01", None), slice("2021-01-01", None)):
        y = x[sl]; e = (1 + y).cumprod()
        out.append(f"{(e.iloc[-1] ** (252 / len(y)) - 1) * 100:5.1f} {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f} {y.mean() / y.std() * np.sqrt(252):4.2f}")
    print(f"{nm:38s} {' | '.join(out)}", flush=True)


def guard(off, w_off=.5, cost=.002):
    w = pd.Series(np.where(off.shift(1).fillna(False), w_off, 1.0), r.index)   # decided on yesterday's close
    return w * r + (1 - w) * bil - w.diff().abs().fillna(0) * cost


if __name__ == "__main__":
    print("[all 2020-03+ | to 2023 | 2024+ | 2021+] CAGR% DD% Sharpe")
    row("stack (A+3D take 4x)", r)
    print(f"stack daily return by prior-day state (mean bp / std bp / Sharpe):")
    qv5 = q.rolling(5).std() * np.sqrt(252)
    # VIX-family closes print ~16:15, after the t-1 MOC that sets w[t]: lag them one extra day (guard() adds the other)
    vx, vxr = X["^VIX"].shift(1), (X["^VIX"] / X["^VIX3M"]).shift(1)
    for nm, s in (("QQQ 5d vol", qv5), ("VIX", vx), ("VIX/VIX3M", vxr)):
        b = pd.qcut(s.shift(1), 5, duplicates="drop")
        g = r.groupby(b, observed=True)
        print(f"  {nm}: " + "  ".join(f"{iv.left:.2f}-{iv.right:.2f}: {m * 1e4:+.0f}/{sd * 1e4:.0f}/{m / sd * np.sqrt(252):.2f}" for iv, m, sd in zip(g.mean().index, g.mean(), g.std())))
    for th in (.25, .30, .35, .40, .50):
        for wo in (.5, .25, 0):
            row(f"QQQ 5d vol>{th:.2f} -> {wo:.2f}", guard(qv5 > th, wo))
    for th in (25, 30, 35):
        for wo in (.5, 0):
            row(f"VIX>{th} -> {wo:.2f}", guard(vx > th, wo))
    for th in (1.0, 1.05, 1.1):
        for wo in (.5, 0):
            row(f"VIX/VIX3M>{th} -> {wo:.2f}", guard(vxr > th, wo))
    dd = E / E.cummax() - 1
    for th in (-.03, -.05, -.07):
        row(f"own DD<{th:.2f} -> 0.50", guard(dd.reindex(r.index) < th, .5))
