"""Oil price changes predict stock returns (Driesprong, Jacobsen & Maat 2008, JFE "Striking oil: another puzzle?"): a rise
in oil lowers next-month stock returns, investors underreact. FRED WTISPLC (monthly WTI spot average, so the month's
change is known at month end; lagged one more month for safety in the second line). Slope t of next-month Nasdaq returns
on the oil log change, and a book: long Nasdaq when last month's oil change < 0... and below its expanding median
[1971-1999 | 2000-2016 | 2017+ | all] (epu_timing.py layout; cash at 0).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/oil_predicts.py"""
import numpy as np
import pandas as pd

f = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
nq = f('NASDAQCOM')
if nq.index[-1] < nq.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month (data ends mid-month): drop it
    nq = nq[nq.index < nq.index[-1].to_period('M').to_timestamp()]
nq = nq.resample('ME').last()
oil = np.log(f('WTISPLC').resample('ME').last())
SIG = {'oil 1m change': oil.diff(), 'oil 1m change, lagged 1m': oil.diff().shift(), 'oil 3m change': oil.diff(3)}
PER = (('1971-1999', '1971', '1999'), ('2000-2016', '2000', '2016'), ('2017+', '2017', '2030'), ('all', '1971', '2030'))
y = nq.pct_change().shift(-1).dropna()
nx = lambda q: q.set_axis(q.index + pd.offsets.MonthEnd(1))   # label by the return month so the period splits are exact


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


print("slope t of next-month Nasdaq  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, s in SIG.items():
    d = nx(pd.DataFrame({'x': s, 'y': y}).dropna())
    print(f"  {lab:26s} " + ' | '.join(f"{tstat(d.x[a:b], d.y[a:b]):+.1f}" for _, a, b in PER))
print("books CAGR Sharpe DD")
print(f"  {'buy-and-hold':34s} " + ' | '.join(show(nx(y)[a:b]) for _, a, b in PER))
for lab, s in SIG.items():
    m = (s <= s.expanding(36).median()).reindex(y.index).fillna(True)
    z = nx(y.where(m, 0))
    print(f"  {'out after big rise: ' + lab:34s} " + ' | '.join(show(z[a:b]) for _, a, b in PER))
