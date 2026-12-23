"""Box manufacturing as a leading indicator (Quantpedia 2025, Belobrad "Alternative market signals: investing with the Box
Manufacturing Index": corrugated box output tracks goods demand ahead of the cycle). FRED IPN32221S (industrial production,
paperboard containers, not seasonally adjusted, so year-on-year growth) and IPG3222S (converted paper products, SA). Monthly
data released mid next month: used 1 month late. Slope t of next 1/12-month Nasdaq Composite returns, then books long when YoY
growth of the 3-month mean is > 0 (or rising vs 3 months ago), else cash, vs buy-and-hold (output_gap.py helpers).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/box_index.py"""
import numpy as np
import pandas as pd

f = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
nq = f('NASDAQCOM')
nq = nq.resample('ME').last()[lambda s, e=nq.index[-1]: s.index.to_period('M') < (e + pd.offsets.BDay(1)).to_period('M')]   # drop a partial last month
yoy = {s: (lambda x: (x.rolling(3).mean().pct_change(12)).resample('ME').last().shift(1))(f(s)) for s in ('IPN32221S', 'IPG3222S')}
SIG = {f'{s} YoY': y for s, y in yoy.items()}
PER = (('1972-1994', '1972', '1994'), ('1995-2009', '1995', '2009'), ('2010+', '2010', '2030'), ('all', '1972', '2030'))
def tstat(x, y):   # same as epu_timing.py
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


print("slope t (12m: overlapping windows, t / sqrt(12))  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, s in SIG.items():
    for h in (1, 12):
        d = pd.DataFrame({'x': s, 'y': nq.shift(-h) / nq - 1}).dropna()
        print(f"  {lab:24s} next {h:2d}m " + ' | '.join(f"{tstat(d.x[a:b], d.y[a:b]) / h ** .5:+.1f}" for _, a, b in PER))   # overlapping h-month windows: t / sqrt(h) (rough)
print("\nbooks CAGR Sharpe DD  [" + ' | '.join(p for p, _, _ in PER) + "]")
y = nq.pct_change().shift(-1)['1972':].dropna()
print(f"  {'buy-and-hold':34s} " + ' | '.join(show(y[a:b]) for _, a, b in PER))
for lab, s in SIG.items():
    for bl, m in (('> 0 (long)', s > 0), ('rising vs 3m ago (long)', s > s.shift(3))):
        m = m.reindex(y.index).fillna(False).astype(bool)
        print(f"  {lab + ' ' + bl:34s} " + ' | '.join(show(y.where(m, 0)[a:b]) for _, a, b in PER))
