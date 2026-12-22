"""Monetary regime timing (Jensen, Mercer & Johnson 1996, JFE "Business conditions, monetary policy, and expected security
returns"; "don't fight the Fed"): stock returns are higher in easing regimes. FRED FEDFUNDS (monthly average, known at
month end). Regime = sign of the fed funds change over the last 6 months (easing < -0.25 pt, tightening > +0.25 pt).
Next-month Nasdaq Composite return by regime and a book long only outside tightening [1971-1999 | 2000-2016 | 2017+ | all]
(epu_timing.py layout; cash at 0).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/fed_regime.py"""
import numpy as np
import pandas as pd

f = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
nqd = f('NASDAQCOM')
nq = nqd.resample('ME').last()
if nqd.index[-1] < nqd.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month (data ends mid-month): drop it
    nq = nq.iloc[:-1]
ff = f('FEDFUNDS').resample('ME').last()
d6 = ff.diff(6)
PER = (('1971-1999', '1971', '1999'), ('2000-2016', '2000', '2016'), ('2017+', '2017', '2030'), ('all', '1971', '2030'))
y = nq.pct_change().dropna()   # labelled by the month it is earned in (signal = prior month end), so period splits do not leak
sig = lambda m: m.shift(1, freq='ME').reindex(y.index).fillna(False).astype(bool)


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


print("next-month Nasdaq mean % (months)  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, m in (('easing', d6 < -.25), ('neutral', d6.abs() <= .25), ('tightening', d6 > .25)):
    m = sig(m)
    print(f"  {lab:11s} " + ' | '.join(f"{y[m][a:b].mean() * 100:+.2f} ({len(y[m][a:b])})" for _, a, b in PER))
print("books CAGR Sharpe DD")
print(f"  {'buy-and-hold':28s} " + ' | '.join(show(y[a:b]) for _, a, b in PER))
for lab, m in (('out when tightening', d6 > .25), ('only when easing', d6 >= -.25)):
    z = y.where(~sig(m), 0)
    print(f"  {lab:28s} " + ' | '.join(show(z[a:b]) for _, a, b in PER))
