"""RSI(14) divergence on QQQ. Pivot = adj close is the min (max) of the 2k+1 sessions around it, known k sessions
later (signal day, no lookahead). Bullish: a pivot low under the previous one (<= 60 sessions back) with RSI higher;
bearish: mirror on highs. Tests: QQQ 21-session forward return after signals; bullish divergence (within the last 5
sessions) as the put trigger of the cash wheel (vs RSI(10) < 30); bearish as the call trigger of the flagship wheel
(0.25d puts, calls only below EMA50 & DD<0).
  deck-stack exec backend -- python -m engine.experiments.rsi_divergence"""
import numpy as np
import pandas as pd
from engine import indicators as ind
from engine.experiments.qqq_wheel import wheel, stats, r10, x

p, r = x.adj, ind.rsi(x.adj, 14)


def divergence(p, r, k, look=60):                                 # lows; pass -p, -r for highs
    piv = np.flatnonzero((p == p.rolling(2 * k + 1, center=True).min()).values)
    out, last = pd.Series(False, p.index), None
    for j in piv:
        if last is not None and j - last <= look and p.iloc[j] < p.iloc[last] and r.iloc[j] > r.iloc[last] and j + k < len(p):
            out.iloc[j + k] = True
        last = j
    return out


fwd = p.shift(-21) / p - 1
ev, res = {"all days": fwd.dropna()}, {}
down = (x.adj < x.ema50) & (x.isortino < 0)
for k in (3, 5):
    bull, bear = divergence(p, r, k), divergence(-p, -r, k)
    ev[f"bull k{k}"], ev[f"bear k{k}"] = fwd[bull].dropna(), fwd[bear].dropna()
    bull5, bear5 = bull.rolling(5).max().astype(bool), bear.rolling(5).max().astype(bool)
    runs = {f"cash wheel, put on bull div k{k}": (lambda d, b=bull5: bool(b.get(d, False)), False),
            f"cash wheel, put on bull div k{k} +let run": (lambda d, b=bull5: bool(b.get(d, False)), True),
            f"flagship, calls on bear div k{k} only": (lambda d: True, ~bear5),
            f"flagship, calls on downtrend or bear div k{k}": (lambda d: True, ~(down | bear5))}
    if k == 3:
        runs |= {"cash wheel, put on RSI10<30 (ref)": (lambda d: r10.get(d, 50) < 30, False),
                 "flagship (ref)": (lambda d: True, ~down)}
    for name, (trig, run) in runs.items():
        e, log, inv = wheel(trig, run)
        res[name] = stats(e) | dict(assigned=sum(1 for x_ in log if x_[1] == "assigned"), invested=inv)
        for h, (a, b) in {"2020-22": ("2020", "2022"), "2023+": ("2023", "2026")}.items():
            res[name][f"cagr {h}"] = stats(e[a:b])["cagr"]
print(pd.DataFrame({n: dict(n=len(s), mean=s.mean(), win=(s > 0).mean(), t=s.mean() / s.std() * len(s) ** .5)
                    for n, s in ev.items()}).T.round(3).to_string(), "\n")
print(pd.DataFrame(res).T.round(3).to_string())
