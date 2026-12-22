"""Excess CAPE yield (Shiller, Black & Jivraj 2020, "CAPE and the COVID crash", and the Shiller online data) and the Fed
model (earnings yield minus the 10-year Treasury yield, Asness 2003 "Fight the Fed model" says it fails): high ECY =
cheap equities vs bonds = higher future excess returns. Goyal-Welch monthly file (CRSP S&P value-weighted with dividends):
CAPE = real index / 10-year mean real E12 (CPI from the cumulative infl column, inflation lagged 1 month); ECY = 1/CAPE -
(lty - trailing 10-year inflation). Slope t of next 1/12-month excess returns per period, then books long (1x) when the
signal is above its expanding median, else T-bills, vs buy-and-hold. CAGR / excess Sharpe / DD.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/cape_ecy.py"""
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
print('Goyal-Welch data end', g.index[-1].date())
cpi = (1 + g.infl.shift().fillna(0)).cumprod()
cape = (g.Index / cpi) / (g.E12 / cpi).rolling(120).mean()
inf10 = cpi.pct_change(120) * 0 + ((cpi / cpi.shift(120)) ** 0.1 - 1)
SIG = {'1/CAPE': 1 / cape, 'excess CAPE yield': 1 / cape - (g.lty - inf10), 'Fed model (E/P - lty)': g.E12 / g.Index - g.lty}
ex = (g.CRSP_SPvw - g.Rfree).shift(-1)
rf = g.Rfree.shift(-1)
PER = (('1927-1964', '1927', '1964'), ('1965-1994', '1965', '1994'), ('1995-2009', '1995', '2009'), ('2010+', '2010', '2030'), ('all', '1927', '2030'))


def tstat(x, y):   # same as epu_timing.py
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z, rf):   # same as combo_forecast.py
    eq = (1 + z + rf).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


ex12 = (1 + g.CRSP_SPvw).rolling(12).apply(np.prod).shift(-12) - (1 + g.Rfree).rolling(12).apply(np.prod).shift(-12)
print('slope t (12m: overlapping windows, t / sqrt(12))  [' + ' | '.join(p for p, _, _ in PER) + ']')
for lab, s in SIG.items():
    for h, y in ((1, ex), (12, ex12)):
        d = pd.DataFrame({'x': s, 'y': y}).dropna()
        print(f"  {lab:24s} next {h:2d}m " + ' | '.join(f"{tstat(d.x[a:b], d.y[a:b]) / h ** .5:+.1f}" for _, a, b in PER))   # overlapping h-month windows: t / sqrt(h) (rough)
print('\nbooks CAGR / excess Sharpe / DD  [' + ' | '.join(p for p, _, _ in PER) + ']')
m = ex.notna() & cape.notna()
print(f"  {'buy-and-hold':34s} " + ' | '.join(show(ex[m][a:b], rf[m][a:b]) for _, a, b in PER))
for lab, s in SIG.items():
    hi = (s > s.expanding(36).median())[m]
    print(f"  {lab + ' > median (long)':34s} " + ' | '.join(show(ex[m].where(hi, 0)[a:b], rf[m][a:b]) for _, a, b in PER))
