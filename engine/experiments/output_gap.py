"""Output gap and price-to-GDP as market timers. Cooper & Priestley 2009 (RFS "Time-varying risk premiums and the output
gap"): the output gap (log industrial production minus a real-time quadratic trend) predicts returns negatively.
Rangvid 2006 (JFE "Output and expected returns"): the ratio of the price level to GDP predicts returns negatively.
FRED INDPRO (monthly, used 1 month late) and GDP (quarterly, used ~2 months after the quarter), Nasdaq Composite
NASDAQCOM. Slope t of next 1/12-month returns (epu_timing.py periods); book long when the signal is in its trailing
bottom half (expanding median), else cash, vs buy-and-hold.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/output_gap.py"""
import numpy as np
import pandas as pd

f = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
nq = f('NASDAQCOM').pipe(lambda s: s.resample('ME').last()[:s.index[-1] + pd.offsets.BDay(1) - pd.offsets.MonthEnd(1)])   # drop a partial last month
ip = np.log(f('INDPRO')).resample('ME').last()
gap = pd.Series({t: ip[:t].iloc[-1] - np.polyval(np.polyfit(np.arange(i + 1), ip[:t].values, 2), i)   # real-time trend
                 for i, t in enumerate(ip.index) if i >= 120}).shift(1)
gdp = np.log(f('GDP'))
gdp.index = gdp.index + pd.offsets.QuarterEnd() + pd.offsets.MonthEnd(2)   # Q released ~1 month after, used the month after
SIG = {'output gap (real time)': gap, 'price / GDP (log)': np.log(nq) - gdp.reindex(nq.index, method='ffill')}
PER = (('1972-1994', '1972', '1994'), ('1995-2009', '1995', '2009'), ('2010+', '2010', '2030'), ('all', '1972', '2030'))


def tstat(x, y):   # same as epu_timing.py
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


print("slope t (12m: t / sqrt(12) for overlap)  ["+ ' | '.join(p for p, _, _ in PER) + "]")
for lab, s in SIG.items():
    for h in (1, 12):
        d = pd.DataFrame({'x': s, 'y': nq.shift(-h) / nq - 1}).dropna()
        print(f"  {lab:24s} next {h:2d}m " + ' | '.join(f"{tstat(d.x[a:b], d.y[a:b]) / h ** .5:+.1f}" for _, a, b in PER))   # overlapping h-month windows: t / sqrt(h) (rough)
print("\nbooks CAGR Sharpe DD  [" + ' | '.join(p for p, _, _ in PER) + "]")
y = nq.pct_change().shift(-1)['1972':].dropna()
print(f"  {'buy-and-hold':34s} " + ' | '.join(show(y[a:b]) for _, a, b in PER))
for lab, s in SIG.items():
    lo = (s < s.expanding(36).median()).reindex(y.index).fillna(False).astype(bool)
    for bl, m in (('bottom half (long)', lo), ('top half', ~lo)):
        print(f"  {lab + ' ' + bl:34s} " + ' | '.join(show(y.where(m, 0)[a:b]) for _, a, b in PER))
