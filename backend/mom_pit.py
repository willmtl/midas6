"""No-hindsight momentum: each year's top N by prior-year dollar volume (DB, 2018+), monthly, QQQ > 200d else cash. Variants on the top-2-by-126d rule."""
import os, numpy as np, pandas as pd, yfinance as yf
from mag7 import Q, mom, run, stats
from swing_portfolio import trend
from swing_scanner import pit_top

sw = trend(Q, "sma200")


def tp(W, X, k, stop=None, trail=False):
    """research: sell a name at the close once it is up k from its entry close, or (stop) down stop from its entry close
    (trail: from its highest close since entry); it stays in cash until a later month re-picks it"""
    W = W.fillna(0)
    B, P, out = W.values, X[W.columns].reindex(W.index).values, W.values.copy()
    ent, sold, hi = np.full(B.shape[1], np.nan), np.zeros(B.shape[1], bool), np.full(B.shape[1], np.nan)
    for i in range(len(B)):
        new = i and W.index[i].month != W.index[i - 1].month
        for j in range(B.shape[1]):
            if B[i, j] == 0:
                ent[j], sold[j] = np.nan, False
                continue
            if new:
                sold[j] = False
            if np.isnan(ent[j]) and not sold[j]:
                ent[j] = hi[j] = P[i, j]
            hi[j] = max(hi[j], P[i, j])
            if sold[j]:
                out[i, j] = 0
            elif P[i, j] / ent[j] - 1 >= k or stop and P[i, j] / (hi[j] if trail else ent[j]) - 1 <= -stop:
                out[i, j], sold[j], ent[j] = 0, True, np.nan
    return pd.DataFrame(out, W.index, W.columns)
for N in (10, 20):
    top = pit_top(N)
    U = sorted({t.replace(".", "-") for s in top.values() for t in s})
    X = yf.download(U, start="2016-01-01", progress=False, auto_adjust=True).Close
    live = pd.DataFrame(False, X.index, X.columns)
    for y, s in top.items():
        if y > X.index[-1].year:   # pit_top's next-year set has no rows yet
            continue
        live.loc[str(y), [t.replace(".", "-") for t in s if t.replace(".", "-") in X]] = True
    live &= X.notna()
    RX, sQ = X.pct_change(fill_method=None), sw.reindex(X.index).fillna(False).astype(float)
    base = mom(X, sw=sQ, live=live)
    V = {"top 2 by 126d (base)": base, "top 3 by 126d": mom(X, K=3, sw=sQ, live=live), "top 2 by 189d": mom(X, L=189, sw=sQ, live=live),
         "top 2 by 252d": mom(X, L=252, sw=sQ, live=live), "top 2 by 63d": mom(X, L=63, sw=sQ, live=live)}
    for K in (2, 3):   # blended lookback: average rank of 63/126/252d returns
        rk = sum((X.pct_change(L, fill_method=None).where(live)).rank(1, ascending=False) for L in (63, 126, 252))
        t = rk.where(live).rank(1, method="first") <= K
        V[f"top {K} by blended 63/126/252d rank"] = t.div(t.sum(axis=1), axis=0).where(X.index.to_series().dt.month.diff().ne(0)).ffill().mul(sQ, axis=0)
    vol = RX.rolling(60).std()   # inverse-vol weights within the picks
    iv = (mom(X, live=live) > 0) / vol   # picks before the switch: switch-off rebalance days must not carry last month's picks
    V["top 2 by 126d, inverse-vol weights"] = iv.div(iv.sum(axis=1), axis=0).where(X.index.to_series().dt.month.diff().ne(0)).ffill().mul(sQ, axis=0)
    rv = X.pct_change(126, fill_method=None) / (vol * 126 ** .5)   # risk-adjusted momentum
    t = rv.where(live).rank(1, ascending=False) <= 2
    V["top 2 by 126d return / vol"] = t.div(t.sum(axis=1), axis=0).where(X.index.to_series().dt.month.diff().ne(0)).ffill().mul(sQ, axis=0)
    V["base + only picks up over 126d"] = base * (X.pct_change(126, fill_method=None) > 0)
    V["base, switch QQQ > 150d"] = mom(X, sw=(Q > Q.rolling(150).mean()).reindex(X.index).fillna(False).astype(float), live=live)
    if os.environ.get("EQ") and N == 10:   # research: save the base book's daily equity for blending
        e = {"mom": run(base, RX, "2018")} | {f"tp{int(k * 100)}": run(tp(base, X, k), RX, "2018") for k in (.1, .2, .3, .4, .5)} \
            | {f"{'t' if t else ''}sl{int(x * 100)}": run(tp(base, X, 9, x, t), RX, "2018") for x in (.05, .1, .15, .2, .25) for t in (False, True)}
        (1 + pd.DataFrame(e)).cumprod().to_csv(os.environ["EQ"])
    for k, W in V.items():
        r = run(W, RX, "2018")
        print(f"N={N:<2} {k:38} {stats(r)} | 2021+ {stats(r['2021':])}")
r = run(pd.DataFrame({"QQQ": 1.}, index=Q.index), start="2018")
print(f"QQQ 2018+ {stats(r)} | 2021+ {stats(r['2021':])}")
