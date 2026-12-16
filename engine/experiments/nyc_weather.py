"""NYC weather and stock returns (Saunders 1993, AER "Stock prices and Wall Street weather"; Hirshleifer & Shumway 2003,
JF "Good day sunshine"): sunny days in New York have higher returns. NOAA GHCN-daily Central Park (USW00094728, raw CSV):
PSUN = % of possible sunshine, ACSH = average sky cover sunrise-sunset (tenths), PRCP = precipitation. Signal is
deseasonalised (minus its calendar-month mean). Same-day Nasdaq Composite return (FRED NASDAQCOM, 1971+), mean bp / t of
sunny (top tercile) minus cloudy (bottom tercile) days and the regression slope t [1971-1999 | 2000-2016 | 2017+ | all].
Same-day only: a morning forecast would be the tradable version, so this is the upper bound.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/nyc_weather.py"""
import numpy as np
import pandas as pd

w = pd.read_csv('engine/.cache/noaa/cpark.csv', index_col='DATE', parse_dates=True, usecols=['DATE', 'PSUN', 'ACSH', 'PRCP'])
nq = pd.read_csv('engine/.cache/fred/NASDAQCOM.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
r = nq.pct_change().dropna()
PER = (('1971-1999', '1971', '1999'), ('2000-2016', '2000', '2016'), ('2017+', '2017', '2030'), ('all', '1971', '2030'))
SIG = {'sunshine % (PSUN)': w.PSUN, 'clear sky (-ACSH)': -w.ACSH, 'dry day (-PRCP>0)': -(w.PRCP > 0).astype(float).where(w.PRCP.notna())}


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


print("good-weather minus bad-weather days, same-day Nasdaq  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, s in SIG.items():
    s = s.dropna()
    s = (s - s.groupby(s.index.month).transform('mean')).reindex(r.index)
    out = []
    for _, a, b in PER:
        d = pd.DataFrame({'x': s[a:b], 'y': r[a:b]}).dropna()
        if len(d) < 250 or d.x.nunique() < 2:
            out.append('n/a'); continue
        hi, lo = d.y[d.x >= d.x.quantile(2 / 3)], d.y[d.x <= d.x.quantile(1 / 3)]
        diff = hi.mean() - lo.mean()
        out.append(f"{diff * 1e4:+5.1f}bp t {diff / np.sqrt(hi.var() / len(hi) + lo.var() / len(lo)):+4.1f} slope t {tstat(d.x, d.y):+4.1f} n {len(d)}")
    print(f"  {lab:20s} " + ' | '.join(out))
