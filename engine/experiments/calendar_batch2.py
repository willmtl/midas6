"""Calendar batch 2 on the Nasdaq Composite (FRED NASDAQCOM, 1971+), mean daily bp / t [1971-1999 | 2000-2016 | 2017+ | all]:
- Payday anomaly (Ma & Pratt 2018, "Payday anomaly"): returns are higher around the mid-month payday; days = the last
  trading day before or on the 15th and the next day, vs all other days.
- Presidential cycle (Hensel & Ziemba; Stovall): year 3 of the US term is strongest, year 2 weakest. Annual return by term year.
- January barometer (Cooper, McConnell & Ovtchinnikov 2006, JFE "The other January effect"): a positive January predicts
  a positive Feb-Dec. Feb-Dec return after up vs down Januaries."""
import numpy as np
import pandas as pd

nq = pd.read_csv('engine/.cache/fred/NASDAQCOM.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
r = nq.pct_change().dropna()
PER = (('1971-1999', '1971', '1999'), ('2000-2016', '2000', '2016'), ('2017+', '2017', '2030'), ('all', '1971', '2030'))


def tt(x):
    return f"{x.mean() * 1e4:+5.1f}bp t {x.mean() / x.std() * len(x) ** .5:+4.1f} n {len(x)}"


d = r.index.to_series()
ym = d.dt.to_period('M')
pre15 = d[d.dt.day <= 15].groupby(ym[d.dt.day <= 15]).max()
pay = d.isin(pre15) | d.shift(1).isin(pre15)
print("payday: days around the 15th minus other days  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, m in (('payday days', pay), ('other days', ~pay)):
    print(f"  {lab:12s} " + ' | '.join(tt(r[m][a:b]) for _, a, b in PER))
diff = r.where(pay).resample('ME').mean() - r.where(~pay).resample('ME').mean()
print("  monthly diff " + ' | '.join(tt(diff[a:b].dropna()) for _, a, b in PER))

yr = nq.resample('YE').last().pct_change().dropna()
if nq.index[-1] < nq.index[-1] + pd.offsets.BYearEnd(0):   # data ends mid-year: no partial last year as a full one
    yr = yr.iloc[:-1]
ty = (yr.index.year - 1) % 4 + 1   # 1 = post-election year (1973, 1977, ...)
print("\npresidential cycle: mean annual return % by term year (n)")
for k in range(1, 5):
    x = yr[ty == k]
    print(f"  year {k}: all {x.mean() * 100:+5.1f}% (n {len(x)}) | <=1999 {x[:'1999'].mean() * 100:+5.1f}% | 2000+ {x['2000':].mean() * 100:+5.1f}%")
y3 = yr[ty == 3] - yr[ty != 3].mean()
print(f"  year 3 minus other years: {y3.mean() * 100:+.1f}% t {y3.mean() / y3.std() * len(y3) ** .5:+.1f}")

m = nq.resample('ME').last()
if nq.index[-1] < nq.index[-1] + pd.offsets.BMonthEnd(0):   # data ends mid-month: no partial last month (Feb-Dec) as a full one
    m = m.iloc[:-1]
jan = (m / m.shift(1) - 1)[m.index.month == 1]
rest = (m.shift(-11) / m - 1)[m.index.month == 1]
print("\nJanuary barometer: Feb-Dec return after up / down January")
for lab, s in (('up Jan', jan > 0), ('down Jan', jan <= 0)):
    x = rest[s].dropna()
    print(f"  {lab:9s} n {len(x)} mean {x.mean() * 100:+5.1f}% hit {(x > 0).mean():.0%} | <=1999 {x[:'1999'].mean() * 100:+5.1f}% | 2000+ {x['2000':].mean() * 100:+5.1f}%")
x = rest.dropna()
u = x[jan.reindex(x.index) > 0]
dn = x[jan.reindex(x.index) <= 0]
print(f"  up minus down: {(u.mean() - dn.mean()) * 100:+.1f}% t {(u.mean() - dn.mean()) / np.sqrt(u.var() / len(u) + dn.var() / len(dn)):+.1f}")


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (252 / len(z)) - 1) * 100:+5.1f}% Shp {z.mean() / z.std() * 252 ** .5:.2f} DD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


tyd = (r.index.year - 1) % 4 + 1
print("\ndaily books CAGR Sharpe DD  [" + ' | '.join(p for p, _, _ in PER) + "]  (cash = 0, no T-bill)")
for lab, w in (('buy-and-hold', 1.0), ('cash in term year 2', np.where(tyd == 2, 0, 1)),
               ('1.5x in year 3, 0.5x in year 2', np.select([tyd == 3, tyd == 2], [1.5, 0.5], 1.0))):
    z = r * w
    print(f"  {lab:32s} " + ' | '.join(show(z[a:b]) for _, a, b in PER))
