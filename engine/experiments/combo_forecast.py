"""Combination forecast of the equity premium (Rapach, Strauss & Zhou 2010, RFS "Out-of-sample equity premium prediction:
combination forecasts and links to the real economy"; Goyal & Welch 2008 found every single predictor fails out of
sample, the equal-weight mean of the 14 single-predictor OLS forecasts is their fix). Goyal-Welch monthly file
(engine/.cache/gw/gw.xlsx, CRSP S&P value-weighted with dividends). Each month: expanding OLS of next-month excess return on
each lagged predictor (inflation lagged 1 extra month), forecasts averaged. Out of sample from 1965: R2 vs the expanding
historical mean, and Campbell-Thompson style timing (weight = forecast / (3 x 5-year variance), clipped 0..1.5, rest in
T-bills) vs buy-and-hold. CAGR / Sharpe (excess) / DD per period.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/combo_forecast.py"""
import re
import zipfile
import numpy as np
import pandas as pd


def sheet(path, n=1):   # no openpyxl in the image: read the xlsx XML directly
    z = zipfile.ZipFile(path)
    ss = [re.sub('<[^>]+>', '', x) for x in re.findall(r'<si>(.*?)</si>', z.read('xl/sharedStrings.xml').decode(), re.S)]
    rows = []
    for r in re.findall(r'<row [^>]*>(.*?)</row>', z.read(f'xl/worksheets/sheet{n}.xml').decode(), re.S):
        d = {}
        for col, attr, v in re.findall(r'<c r="([A-Z]+)\d+"([^>]*)>(?:<f>.*?</f>)?<v>(.*?)</v>', r):
            d[col] = ss[int(v)] if 't="s"' in attr else float(v)
        rows.append(d)
    df = pd.DataFrame(rows[1:])
    df.columns = [rows[0].get(c, c) for c in df.columns]
    return df.replace('NaN', np.nan)


g = sheet('engine/.cache/gw/gw.xlsx')
g.index = pd.to_datetime(g.yyyymm.astype(int).astype(str), format='%Y%m') + pd.offsets.MonthEnd()
g = g.drop(columns='yyyymm').astype(float)
ex = g.CRSP_SPvw - g.Rfree
X = pd.DataFrame({'dp': np.log(g.D12) - np.log(g.Index), 'dy': np.log(g.D12) - np.log(g.Index.shift()),
                  'ep': np.log(g.E12) - np.log(g.Index), 'de': np.log(g.D12) - np.log(g.E12), 'svar': g.svar,
                  'bm': g['b/m'], 'ntis': g.ntis, 'tbl': g.tbl, 'lty': g.lty, 'ltr': g.ltr, 'tms': g.lty - g.tbl,
                  'dfy': g.BAA - g.AAA, 'dfr': g.corpr - g.ltr, 'infl': g.infl.shift()})
d = X.join(ex.shift(-1).rename('y'))['1927':].dropna()
fc = {}
for t in d['1964-12':].index[:-1]:
    h = d[:t]
    fit = [np.polyval(np.polyfit(h[k].values[:-1], h.y.values[:-1], 1), h[k].iloc[-1]) for k in X]   # y known through t
    fc[t] = dict(combo=np.mean(fit), mean=h.y.iloc[:-1].mean())
fc = pd.DataFrame(fc).T
y = d.y.reindex(fc.index)
var = ex.rolling(60).var().reindex(fc.index)
PER = (('1965-1994', '1965', '1994'), ('1995-2009', '1995', '2009'), ('2010+', '2010', '2030'), ('all', '1965', '2030'))
print('OOS R2 vs historical mean  [' + ' | '.join(p for p, _, _ in PER) + ']')
print('  combination ' + ' | '.join(f"{(1 - ((y - fc.combo)[a:b] ** 2).sum() / ((y - fc['mean'])[a:b] ** 2).sum()) * 100:+.2f}%" for _, a, b in PER))
rf = g.Rfree.shift(-1).reindex(fc.index)


def show(z, rf):
    eq = (1 + z + rf).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


print('timing books CAGR / excess Sharpe / DD')
for lab, w in (('buy-and-hold', pd.Series(1.0, fc.index)), ('historical mean weight', (fc['mean'] / 3 / var).clip(0, 1.5)),
               ('combination weight', (fc.combo / 3 / var).clip(0, 1.5)), ('combination > 0 (in/out)', (fc.combo > 0).astype(float))):
    z = w * y
    print(f"  {lab:26s} avg w {w.mean():.2f} " + ' | '.join(show(z[a:b], rf[a:b]) for _, a, b in PER))
