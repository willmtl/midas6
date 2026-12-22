"""Toward CAGR up, DD down, Sharpe >= 2 on the no-hindsight mix (2018+; PIT top 10 book + PIT 100 playbook N=10, >= 9% under the 60d POC).
Overlays on the mix's daily returns, all decided on yesterday's data: vol targeting, the mix's own equity trend, SPY/QQQ regime,
VIX level, and parking the off-risk part in T-bills (BIL), bonds (TLT) or gold (GLD). 0.1% cost per unit of daily exposure change."""
import numpy as np, pandas as pd, yfinance as yf
from mag7 import stats
from price_action2 import B, play
from volume_profile import F
from swing_portfolio import sim

tr = [q for q, p in zip(play, F.vs_poc) if p <= -.09]
X = yf.download(["SPY", "QQQ", "BIL", "TLT", "GLD", "^VIX"], start="2016-01-01", progress=False, auto_adjust=True).Close
R = X.pct_change().fillna(0)
mix = {N: sim(tr, 10, .002, mb.index.to_series(), mb, True)[3].pct_change().fillna(0) for N, mb in B.items()}
mix["PIT10 unfiltered"] = sim(play, 10, .002, B[10].index.to_series(), B[10], True)[3].pct_change().fillna(0)


def per(r):
    r = r["2018":]
    return f"{stats(r)} | {stats(r[:'2019'])} | {stats(r['2020':'2023'])} | {stats(r['2024':])}"


def overlay(m, w, park="BIL"):
    """w = exposure to the mix (0..lev), known at yesterday's close; the rest in `park`"""
    w = w.reindex(m.index).ffill().fillna(0).shift(1).fillna(0)
    alt = R[park].reindex(m.index).fillna(0) if park else 0
    return w * m + (1 - w).clip(lower=0) * alt - (w - 1).clip(lower=0) * R["BIL"].reindex(m.index).fillna(0) - .001 * w.diff().abs().fillna(0)


if __name__ == "__main__":
    for name, m in mix.items():
        eq = (1 + m).cumprod(); spy, qqq, vix = (X[k].reindex(m.index).ffill() for k in ("SPY", "QQQ", "^VIX"))
        vol = m.rolling(20).std() * 252 ** .5
        V = {"none": pd.Series(1., m.index)}
        for tv in (.2, .25, .3, .4):
            V[f"vol target {tv:.0%} (max 1x)"] = (tv / vol).clip(upper=1)
            V[f"vol target {tv:.0%} (max 1.5x)"] = (tv / vol).clip(upper=1.5)
        for L in (20, 50, 100):
            V[f"mix equity > its {L}d avg"] = (eq > eq.rolling(L).mean()).astype(float)
        V["SPY > 200d"] = (spy > spy.rolling(200).mean()).astype(float)
        V["QQQ > 150d"] = (qqq > qqq.rolling(150).mean()).astype(float)
        V["VIX < 30"] = (vix.shift(1) < 30).astype(float)   # VIX close prints ~16:15: not known at the same close
        V["mix > 50d & vol target 30% max 1.5x"] = V["mix equity > its 50d avg"] * V["vol target 30% (max 1.5x)"]
        V["mix > 50d & vol target 25% max 1x"] = V["mix equity > its 50d avg"] * V["vol target 25% (max 1x)"]
        print(f"\n== {name if isinstance(name, str) else f'PIT{name} + POC playbook'}: CAGR DD sharpe 2018+ | 2018-19 | 2020-23 | 2024+")
        for lab, w in V.items():
            for park in (("BIL", "TLT", "GLD") if lab != "none" else ("BIL",)):
                print(f"{lab:38} park {park}: {per(overlay(m, w, park))}")
