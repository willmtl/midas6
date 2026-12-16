"""Macro timing of the index from FRED series, monthly, signal known at month end:
- Growth-trend timing (Philosophical Economics 2016, "Growth and trend: a simple, powerful technique for timing the
  stock market"): out of the market only when the unemployment rate is above its 12-month mean (recession risk) AND
  the price is below its 10-month mean; UNRATE lagged one month for the release delay.
- Term spread (Estrella & Mishkin 1998; Campbell 1987): 10y - 3m Treasury (T10Y3M); out when inverted.
- Credit spread (Gilchrist & Zakrajsek 2012): Moody's BAA - 10y (BAA10Y); out when above its 12-month mean + rising.
- Financial conditions (Chicago Fed NFCI): out when NFCI > 0 (tighter than average).
Cash earns DTB3. SPY / QQQ total return (data.bars adj_close). CAGR / Sharpe / max DD [all | <=2021 | 2022+],
plus a 10-month SMA alone (Faber 2007) as the control.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/macro_timing.py"""
import numpy as np
import pandas as pd
from engine import data

M = lambda s: s.resample('ME').last()
ur = M(data.fred('UNRATE').astype(float)).shift(1)   # March figure is released in early April
ts = M(data.fred('T10Y3M').astype(float))
cr = M(data.fred('BAA10Y').astype(float))
nf = M(data.fred('NFCI').astype(float))
cash = M(data.fred('DTB3').astype(float)) / 1200


def show(x):
    def one(s):
        eq = (1 + s).cumprod()
        return (f"CAGR {(eq.iloc[-1] ** (12 / len(s)) - 1) * 100:+5.1f}% Shp {(s - cash.reindex(s.index)).mean() / s.std() * 12 ** .5:.2f}"
                f" DD {(eq / eq.cummax() - 1).min() * 100:+4.0f}%")
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    p = M(data.bars(tk, '2000-01-01').adj_close)
    nxt = p.pct_change().shift(-1)
    sma = p > p.rolling(10).mean()
    rules = {'buy-and-hold': pd.Series(True, p.index), '10-month SMA (control)': sma,
             'growth-trend (UNRATE & SMA)': ~((ur > ur.rolling(12).mean()).reindex(p.index) & ~sma),
             'term spread > 0': ts.reindex(p.index) > 0,
             'credit spread not widening': ~((cr > cr.rolling(12).mean()) & (cr > cr.shift(1))).reindex(p.index),
             'NFCI <= 0': nf.reindex(p.index) <= 0}
    print(f"\n{tk} {p.index[0]:%Y-%m}..  [all | <=2021 | 2022+]")
    for lab, on in rules.items():
        r = nxt.where(on, cash.shift(-1).reindex(p.index)).dropna()['2001':]
        print(f"  {lab:30s} in {on.reindex(r.index).mean():4.0%} {show(r)}")
