"""Macro timing of the index from FRED series, monthly, signal known at month end:
- Growth-trend timing (Philosophical Economics 2016, "Growth and trend: a simple, powerful technique for timing the
  stock market"): out of the market only when the unemployment rate is above its 12-month mean (recession risk) AND
  the price is below its 10-month mean; UNRATE lagged one month for the release delay.
- Term spread (Estrella & Mishkin 1998; Campbell 1987): 10y - 3m Treasury (T10Y3M); out when inverted.
- Credit spread (Gilchrist & Zakrajsek 2012): Moody's BAA - 10y (BAA10Y); out when above its 12-month mean + rising.
- Financial conditions (Chicago Fed NFCI): out when NFCI > 0 (tighter than average).
Cash earns DTB3. SPY / QQQ total return (income_etfs.total_return: adj_close is split-only). CAGR / Sharpe / max DD [all | <=2021 | 2022+],
plus a 10-month SMA alone (Faber 2007) as the control.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/macro_timing.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return

M = lambda s: s.resample('ME').last()
ur = M(data.fred('UNRATE').astype(float)).shift(1)   # March figure is released in early April
ts = M(data.fred('T10Y3M').astype(float).shift())   # FRED lag 1: d's print lands after d's close
cr = M(data.fred('BAA10Y').astype(float).shift())   # day d is posted the next day
nf = M(data.fred('NFCI').astype(float).pipe(lambda s: s.set_axis(s.index + pd.Timedelta(days=5))))   # week ending Fri is released the next Wed
cash = M(data.fred('DTB3').astype(float)) / 1200


def show(x):
    def one(s):
        eq = (1 + s).cumprod()
        return (f"CAGR {(eq.iloc[-1] ** (12 / len(s)) - 1) * 100:+5.1f}% Shp {(s - cash.reindex(s.index)).mean() / s.std() * 12 ** .5:.2f}"
                f" DD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}%")
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    p = total_return(tk, '2000-01-01')[0].pipe(lambda s: M(s)[:s.index[-1] + pd.offsets.BDay(1) - pd.offsets.MonthEnd(1)])   # drop a partial last month
    nxt = p.pct_change().shift(-1)
    sma = p > p.rolling(10).mean()
    rules = {'buy-and-hold': pd.Series(True, p.index), '10-month SMA (control)': sma,
             'growth-trend (UNRATE & SMA)': ~((ur > ur.rolling(12).mean()).reindex(p.index) & ~sma),
             'term spread > 0': ts.reindex(p.index) > 0,
             'credit spread not widening': ~((cr > cr.rolling(12).mean()) & (cr > cr.shift(1))).reindex(p.index),
             'NFCI <= 0': nf.reindex(p.index) <= 0}
    print(f"\n{tk} {p.index[0]:%Y-%m}..  [all | <=2021 | 2022+]")
    for lab, on in rules.items():
        r = nxt.where(on, cash.reindex(p.index))[nxt.notna()].dropna()['2001':]   # cash: month-end T-bill rate, known when the month starts
        print(f"  {lab:30s} in {on.reindex(r.index).mean():4.0%} {show(r)}")
