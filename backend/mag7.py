"""Mag 7 alpha study: rules vs holding all 7 equal weight (same hindsight bias), 2013+, 0.1% cost per turnover.
Weights are set on the close and earn the next day's return."""
import numpy as np, pandas as pd, yfinance as yf
from swing_scanner import rsi

M7 = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"]
px = yf.download(M7 + ["QQQ"], start="2011-01-01", progress=False, auto_adjust=True).Close
R = px.pct_change()
P, Q = px[M7], px["QQQ"]


def run(W):
    W = W.fillna(0).loc["2013":]
    r = (W.shift() * R[W.columns].loc["2013":]).sum(axis=1) - W.diff().abs().sum(axis=1) * .001
    return r


def stats(r):
    e = (1 + r).cumprod()
    return f"{100 * (e.iloc[-1] ** (252 / len(r)) - 1):5.1f}% {100 * (e / e.cummax() - 1).min():4.0f}% sh {r.mean() / r.std() * 252 ** .5:4.2f}"


live = P.notna()
ew = live.div(live.sum(axis=1), axis=0)
up = P > P.rolling(200).mean()
S = {"QQQ": pd.DataFrame({"QQQ": 1.}, index=px.index), "equal weight (benchmark)": ew}
for L in (63, 126, 252):
    for K in (2, 3):
        m = P.pct_change(L)
        top = m.rank(1, ascending=False) <= K
        mo = top.div(top.sum(axis=1), axis=0).where(P.index.to_series().dt.month.diff().ne(0)).ffill()   # monthly rebalance
        S[f"momentum top {K}, {L}d"] = mo
for x in ("NVDA", "TSLA"):   # is it one name?
    m = P.drop(columns=x).pct_change(126)
    top = m.rank(1, ascending=False) <= 2
    S[f"momentum top 2, 126d, no {x}"] = top.div(top.sum(axis=1), axis=0).where(P.index.to_series().dt.month.diff().ne(0)).ffill()
S["momentum top 2, 126d, QQQ > 200d else cash"] = S["momentum top 2, 126d"].mul(Q > Q.rolling(200).mean(), axis=0)
S["each above its 200d, else cash"] = up.div(live.sum(axis=1), axis=0)
for lo in (10, 20):   # RSI(2) dip in an uptrend: one extra 1/7 slot until close > 5d average
    r2s = pd.DataFrame({t: pd.Series(rsi(P[t].dropna(), 2), P[t].dropna().index) for t in M7}).reindex(P.index)
    inn = pd.DataFrame(np.nan, P.index, M7)
    inn[(r2s < lo) & up] = 1
    inn[P > P.rolling(5).mean()] = 0
    inn = inn.ffill().fillna(0)
    S[f"equal weight + RSI(2)<{lo} dip tilt"] = (ew + inn / 7).div((ew + inn / 7).sum(axis=1), axis=0)
dd = P / P.rolling(252, min_periods=1).max() - 1
for x in (-.15, -.25):   # overweight names down x% or more from the 1-year high
    tilt = ew * (1 + (dd <= x))
    S[f"equal weight, 2x names down {-x:.0%}+"] = tilt.div(tilt.sum(axis=1), axis=0)
print(f"{'':42} {'2013-2026':>22} | {'2013-2019':>22} | {'2020-2026':>22}")
for k, W in S.items():
    r = run(W)
    print(f"{k:42} {stats(r)} | {stats(r[:'2019'])} | {stats(r['2020':])}")
print("now, 126d return:", P.pct_change(126).iloc[-1].sort_values(ascending=False).round(2).to_dict())
print(f"QQQ vs 200d: {Q.iloc[-1] / Q.rolling(200).mean().iloc[-1] - 1:+.1%}, last {Q.index[-1].date()}")
