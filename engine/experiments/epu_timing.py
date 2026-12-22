"""Economic policy uncertainty timing (Baker, Bloom & Davis 2016, QJE index; Brogaard & Detzel 2015, MS "The asset-pricing
implications of government economic policy uncertainty": high EPU -> higher expected market returns over 1-3 years and
lower contemporaneous). FRED USEPUINDXD (daily newspaper EPU, 1985+) and EMVOVERALLEMV (monthly equity-market volatility
tracker), Nasdaq Composite price index (FRED NASDAQCOM). Monthly: signal = log of the month's mean EPU minus its trailing
12-month mean (and the EMV level, published with ~1 month lag so lagged 1 extra month). Slope t of next 1/3/12-month
Nasdaq returns [1986-2004 | 2005-2016 | 2017+ | all]; book long Nasdaq next month when the EPU shock is in its trailing
top half (expanding median), else cash, vs buy-and-hold.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/epu_timing.py"""
import numpy as np
import pandas as pd

f = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
nq = f('NASDAQCOM').pipe(lambda s: s.resample('ME').last()[:s.index[-1] + pd.offsets.BDay(1) - pd.offsets.MonthEnd(1)])   # drop a partial last month
epu = np.log(f('USEPUINDXD').shift(1, freq='D').resample('ME').mean())   # day-t EPU is published after t: lag 1
emv = f('EMVOVERALLEMV').resample('ME').last().shift(1)   # published with a lag
SIG = {'EPU shock': epu - epu.rolling(12).mean().shift(), 'EPU level (log)': epu, 'EMV level (lagged)': np.log(emv)}
PER = (('1986-2004', '1986', '2004'), ('2005-2016', '2005', '2016'), ('2017+', '2017', '2030'), ('all', '1986', '2030'))


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


print("slope t (3m/12m windows overlap: t / sqrt(h), rough)  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, s in SIG.items():
    for h in (1, 3, 12):
        d = pd.DataFrame({'x': s, 'y': nq.shift(-h) / nq - 1}).dropna()
        print(f"  {lab:20s} next {h:2d}m " + ' | '.join(f"{tstat(d.x[a:b], d.y[a:b]) / h ** .5:+.1f}" for _, a, b in PER))
print("\nbooks CAGR Sharpe DD  [" + ' | '.join(p for p, _, _ in PER) + "]")
y = nq.pct_change().shift(-1)
print(f"  {'buy-and-hold':30s} " + ' | '.join(show(y['1986':].dropna()[a:b]) for _, a, b in PER))
for lab, s in SIG.items():
    hi = s > s.expanding(36).median()
    for bl, m in (('top half', hi), ('bottom half', ~hi & s.notna())):
        z = y.where(m, 0)[y.notna()]['1986':]   # NaN next return (last month) is not a cash month
        print(f"  {lab + ' ' + bl:30s} " + ' | '.join(show(z[a:b]) for _, a, b in PER))
