"""Baker & Wurgler (2006, JF "Investor sentiment and the cross-section of stock returns"; 2007 JEP) sentiment index:
high sentiment is followed by low returns, strongest for speculative stocks, so the Nasdaq Composite (FRED NASDAQCOM)
should be hit hardest. Index from Wurgler's site (Investor_Sentiment_Data_20190327_POST.xlsx, 1965-07..2018-12, SENT
and the macro-orthogonalised SENT^; parsed from the xlsx XML because openpyxl is not installed). The index uses
year-end-lagged components but is published later, so it is lagged 1 extra month. Slope t of next 1/12-month Nasdaq
returns [1972-1994 | 1995-2018 | all]; book long when sentiment is below its expanding median, else cash.
Data end in 2018, so this cannot reach the 2020+ wheel; a check of the claim only.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/bw_sentiment.py"""
import re
import zipfile
import numpy as np
import pandas as pd


def tstat(x, y):   # same as epu_timing.py
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (12 / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


xml = zipfile.ZipFile('engine/.cache/bw/sent.xlsx').read('xl/worksheets/sheet2.xml').decode()
rows = [dict(re.findall(r'<c r="([A-Z]+)\d+"[^>]*>(?:<f>.*?</f>)?<v>(.*?)</v>', r)) for r in re.findall(r'<row [^>]*>(.*?)</row>', xml)]
df = pd.DataFrame([r for r in rows if r.get('A', '').isdigit() and len(r['A']) == 6 and r.get('C', '.') != '3'])
df.index = pd.to_datetime(df.A, format='%Y%m') + pd.offsets.MonthEnd(0)
SIG = {'SENT': pd.to_numeric(df.C, errors='coerce').shift(1), 'SENT^ (orthogonal)': pd.to_numeric(df.B, errors='coerce').shift(1)}
nq = pd.read_csv('engine/.cache/fred/NASDAQCOM.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna().resample('ME').last()
PER = (('1972-1994', '1972', '1994'), ('1995-2018', '1995', '2018'), ('all', '1972', '2018'))
print("slope t (12m: overlapping windows, t / sqrt(12))  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, s in SIG.items():
    for h in (1, 12):
        d = pd.DataFrame({'x': s, 'y': nq.shift(-h) / nq - 1}).dropna()
        print(f"  {lab:20s} next {h:2d}m " + ' | '.join(f"{tstat(d.x[a:b], d.y[a:b]) / h ** .5:+.1f}" for _, a, b in PER))   # overlapping h-month windows: t / sqrt(h) (rough)
print("\nbooks CAGR Sharpe DD  [" + ' | '.join(p for p, _, _ in PER) + "]")
y = nq.pct_change().shift(-1)
print(f"  {'buy-and-hold':30s} " + ' | '.join(show(y[a:b].dropna()) for _, a, b in PER))
for lab, s in SIG.items():
    lo = s < s.expanding(36).median()
    for bl, m in (('low half', lo), ('high half', ~lo & s.notna())):
        z = y.where(m, 0)
        print(f"  {lab + ' ' + bl:30s} " + ' | '.join(show(z[a:b].dropna()) for _, a, b in PER))
