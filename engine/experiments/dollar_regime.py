"""Dollar-trend regime for Nasdaq (follow-up of intermarket.py, where QQQ only when UUP < SMA200 gave Sharpe 1.13 vs 0.85
buy-and-hold over 2017-2026). Long history check from FRED CSVs (curl'd to engine/.cache/fred): NASDAQCOM (price index,
no dividends, 1971+), dollar = DTWEXM (major currencies, 1973-2019) spliced by returns into DTWEXBGS (broad, 2006+) at 2006.
Rule: long Nasdaq when the dollar was below its n-day SMA two closes before (FRED lag 1), else cash (no interest), 2 bp per switch.
CAGR / Sharpe / DD by period, several n, plus 3/6/12-month dollar momentum < 0 as variants.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/dollar_regime.py"""
import numpy as np
import pandas as pd

f = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
nq, m, b = f('NASDAQCOM'), f('DTWEXM'), f('DTWEXBGS')
usd = pd.concat([m[:'2005'], b['2006':] / b['2006':].iloc[0] * m[:'2005'].iloc[-1]])
d = pd.DataFrame({'nq': nq, 'usd': usd}).dropna()
r = d.nq.pct_change()
PER = [('1975-1989', '1975', '1989'), ('1990-1999', '1990', '1999'), ('2000-2009', '2000', '2009'), ('2010-2016', '2010', '2016'),
       ('2017-2021', '2017', '2021'), ('2022+', '2022', '2030'), ('all 1975+', '1975', '2030')]   # 1975+: DTWEXM starts 1973-01, SMA300 warm-up ends 1974-03 (cash before)


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (252 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 252 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


RULES = {'buy-and-hold': pd.Series(1.0, d.index)}
for n in (50, 100, 200, 300):
    RULES[f'USD < SMA{n}'] = (d.usd < d.usd.rolling(n).mean()).astype(float)
for k in (63, 126, 252):
    RULES[f'USD {k}d mom < 0'] = (d.usd.pct_change(k) < 0).astype(float)
RULES['Nasdaq > SMA200 (control)'] = (d.nq > d.nq.rolling(200).mean()).astype(float)
print("CAGR Sharpe DD per period (Nasdaq Composite price index)")
print(f"{'':26s}" + ''.join(f"{p:>20s}" for p, _, _ in PER))
for lab, pos in RULES.items():
    pos = pos.shift() if lab.startswith('USD') else pos   # FRED dollar index for day t is published after t: lag 1
    z = pos.shift() * r - pos.diff().abs() * 2e-4
    print(f"{lab:26s}" + ''.join(f"{show(z[a:e]):>20s}" for _, a, e in PER) + f"  in {pos['1975':].mean():.0%}")
