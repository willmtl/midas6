#!/usr/bin/env python3
"""TREND INDICATOR HEAD-TO-HEAD: 12-month momentum vs SMA vs Donchian vs MACD as a long/cash switch.

Each rule decides on the close, trades the next close (signal shifted one day), 5 bps per switch, cash earns
the 13-week T-bill (^IRX). Total-return closes (Yahoo auto_adjust). Each indicator gets a small parameter grid:
- TSMOM     hold if the L-day return > 0, L in 63/126/189/252
- SMA       hold if close > SMA(N), N in 50/100/150/200/250; plus 50/200 crossover
- DONCHIAN  enter on close above the prior N-day high, exit on close below the prior M-day low
- MACD      hold if MACD line > signal, scale 1x/2x/4x of (12,26,9); plus MACD line > 0 at 1x
Walk-forward: pick each indicator's best parameter by Sharpe on data before 2021, report it on 2021+.
Grid median shows how sensitive the indicator is to its parameter.

Run in the backend container:
  deck-stack exec backend -- python -u engine/experiments/trend_4way.py
"""
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf

TICKERS = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "GLD", "DBC"]
COST = 0.0005
SPLIT = "2021-01-01"


def donchian(c, n, m):
    hi, lo = c.rolling(n).max().shift(1), c.rolling(m).min().shift(1)
    pos, out = 0, []
    for p, h, l in zip(c, hi, lo):
        pos = 1 if p > h else 0 if p < l else pos
        out.append(pos)
    return pd.Series(out, c.index)


def macd(c, k, zero=False):
    line = c.ewm(span=12 * k).mean() - c.ewm(span=26 * k).mean()
    return (line > 0) if zero else (line > line.ewm(span=9 * k).mean())


RULES = {
    "TSMOM": {f"{n}d": (lambda c, n=n: c > c.shift(n)) for n in (63, 126, 189, 252)},
    "SMA": {**{f"{n}": (lambda c, n=n: c > c.rolling(n).mean()) for n in (50, 100, 150, 200, 250)},
            "50/200x": lambda c: c.rolling(50).mean() > c.rolling(200).mean()},
    "DONCHIAN": {f"{n}/{m}": (lambda c, n=n, m=m: donchian(c, n, m))
                 for n, m in ((20, 10), (55, 20), (100, 50), (200, 100), (252, 126))},
    "MACD": {**{f"{k}x": (lambda c, k=k: macd(c, k)) for k in (1, 2, 4)}, "1x>0": lambda c: macd(c, 1, True)},
}


def stats(r):
    eq = (1 + r).cumprod()
    yrs = len(r) / 252
    return dict(cagr=eq.iloc[-1] ** (1 / yrs) - 1, sharpe=r.mean() / r.std() * np.sqrt(252),
                mdd=(eq / eq.cummax().clip(lower=1) - 1).min())   # clip: drawdown from the 1.0 start too


def run(c, cash, sig):
    pos = sig.astype(float).shift(1).fillna(0)  # decided at close t, held from t+1
    ret = c.pct_change().fillna(0)
    return pos * ret + (1 - pos) * cash - pos.diff().abs().fillna(0) * COST, pos


if __name__ == "__main__":
    px = yf.download(TICKERS, start="1993-01-01", progress=False, auto_adjust=True)["Close"]
    irx = yf.download("^IRX", start="1993-01-01", progress=False)["Close"].squeeze()
    cash = (irx.reindex(px.index).ffill() / 100 / 252).fillna(0)

    rows = []
    for tk in TICKERS:
        c = px[tk].dropna()
        cs = cash.reindex(c.index).fillna(0)
        warm = c.index[252]  # every rule has its lookback filled
        bh = c.pct_change().fillna(0)
        for per, sl in (("pre", slice(warm, "2020-12-31")), ("post", slice(SPLIT, None))):
            rows.append(dict(tk=tk, ind="BUYHOLD", p="-", per=per, inpos=1.0, switches=0, **stats(bh[sl])))
        for ind, grid in RULES.items():
            for p, f in grid.items():
                r, pos = run(c, cs, f(c))
                for per, sl in (("pre", slice(warm, "2020-12-31")), ("post", slice(SPLIT, None))):
                    yrs = len(pos[sl]) / 252
                    rows.append(dict(tk=tk, ind=ind, p=p, per=per, inpos=pos[sl].mean(),
                                     switches=pos[sl].diff().abs().sum() / yrs, **stats(r[sl])))
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 200)

    print(f"\n=== Walk-forward: parameter chosen on pre-2021 Sharpe, scored 2021+ (cost {COST * 1e4:.0f} bps/switch)")
    out = []
    for (tk, ind), g in df.groupby(["tk", "ind"], sort=False):
        pre, post = g[g.per == "pre"], g[g.per == "post"]
        best = pre.loc[pre.sharpe.idxmax(), "p"]
        b = post[post.p == best].iloc[0]
        out.append(dict(tk=tk, ind=ind, p=best, pre_sh=pre.sharpe.max(), post_cagr=b.cagr, post_sh=b.sharpe,
                        post_mdd=b.mdd, inpos=b.inpos, sw_yr=b.switches, grid_med_post_sh=post.sharpe.median()))
    wf = pd.DataFrame(out)
    print(wf.to_string(index=False, float_format=lambda x: f"{x:.2f}"))

    print("\n=== Mean across tickers (walk-forward pick, 2021+)")
    print(wf.groupby("ind", sort=False)[["pre_sh", "post_cagr", "post_sh", "post_mdd", "grid_med_post_sh", "sw_yr"]]
          .mean().to_string(float_format=lambda x: f"{x:.2f}"))

    print("\n=== Full period (warm-up to today), every parameter, SPY and QQQ")
    full = []
    for tk in ("SPY", "QQQ"):
        c = px[tk].dropna()
        cs = cash.reindex(c.index).fillna(0)
        sl = slice(c.index[252], None)
        full.append(dict(tk=tk, ind="BUYHOLD", p="-", **stats(c.pct_change().fillna(0)[sl])))
        for ind, grid in RULES.items():
            for p, f in grid.items():
                full.append(dict(tk=tk, ind=ind, p=p, **stats(run(c, cs, f(c))[0][sl])))
    print(pd.DataFrame(full).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
