"""Consumer sentiment and jobless claims as Nasdaq timing.
- Lemmon & Portniaguina 2006 (RFS, "Consumer confidence and asset prices"): high consumer confidence predicts low future
  returns (mainly small caps). FRED UMCSENT (Michigan, monthly), lagged 1 extra month for release; level minus its
  trailing 36-month mean (no trend), and the 3-month change.
- Boyd, Hu & Jagannathan 2005 (JF, "The stock market's reaction to unemployment news"): rising unemployment is good news
  for stocks in expansions (rates fall). FRED ICSA weekly initial claims, month-end 4-week mean vs a year earlier (log).
Slope t of next 1/3/12-month Nasdaq returns [1986-2004 | 2005-2016 | 2017+ | all]; books long Nasdaq next month when the
signal is in its rolling 36-month top / bottom half, else cash, vs buy-and-hold (epu_timing.py layout).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/sentiment_claims.py"""
import numpy as np
import pandas as pd

f = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
nq = f('NASDAQCOM').pipe(lambda s: s.resample('ME').last()[:s.index[-1] + pd.offsets.BDay(1) - pd.offsets.MonthEnd(1)])   # drop a partial last month
um = f('UMCSENT').resample('ME').last().shift(1)   # published around month end
cl = np.log(f('ICSA').rolling(4).mean().pipe(lambda s: s.set_axis(s.index + pd.Timedelta(days=5))).resample('ME').last())   # week ending Sat is released the next Thu
SIG = {'sentiment vs 36m mean': um - um.rolling(36).mean(), 'sentiment 3m change': um.diff(3),
       'claims 4wk vs 1y ago': cl - cl.shift(12)}
PER = (('1986-2004', '1986', '2004'), ('2005-2016', '2005', '2016'), ('2017+', '2017', '2030'), ('all', '1986', '2030'))
def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


print("slope t (overlapping for 3m/12m)  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, s in SIG.items():
    for h in (1, 3, 12):
        d = pd.DataFrame({'x': s, 'y': nq.shift(-h) / nq - 1}).dropna()
        print(f"  {lab:20s} next {h:2d}m " + ' | '.join(f"{tstat(d.x[a:b], d.y[a:b]):+.1f}" for _, a, b in PER))
print("\nbooks CAGR Sharpe DD  [" + ' | '.join(p for p, _, _ in PER) + "]")
y = nq.pct_change().shift(-1)
print(f"  {'buy-and-hold':30s} " + ' | '.join(show(y['1986':].dropna()[a:b]) for _, a, b in PER))
for lab, s in SIG.items():
    hi = s > s.rolling(36).median()
    for bl, m in (('top half', hi), ('bottom half', ~hi & s.rolling(36).median().notna())):
        z = y.where(m, 0)[y.notna()]['1986':]   # NaN next return (last month) is not a cash month
        print(f"  {lab + ' ' + bl:30s} " + ' | '.join(show(z[a:b]) for _, a, b in PER))
