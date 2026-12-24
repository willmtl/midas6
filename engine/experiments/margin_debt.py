"""FINRA customer margin debt as a market-timing signal (Rapach, Ringgenberg & Zhou 2016 style leverage-sentiment;
"margin debt growth peaks before crashes", Advisor Perspectives / dshort): fast growth of margin debit balances
signals overextended leverage and lower future returns. FINRA margin-statistics.xlsx 1997-01..2026-11 (curl'd to
engine/.cache/finra; parsed from the sheet XML, no openpyxl in the image). Released the following month, so month m's
figure is used from the end of month m+1. Signals: 12-month growth of debit balances, its z-score against the
trailing 10 years, and investor leverage = debit / (free credit cash + margin). Slope t of next 1 / 3-month SPY and
QQQ returns [all | <=2021 | 2022+] and a book: in the market unless 12-month growth > 40% (or the trailing-only top
decile), cash earns DTB3. CAGR / excess Sharpe / max DD.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/margin_debt.py"""
import re
import zipfile
import numpy as np
import pandas as pd
from engine import data

xml = zipfile.ZipFile('engine/.cache/finra/margin.xlsx').read('xl/worksheets/sheet1.xml').decode()
rows = [re.findall(r'<(?:t|v)>([^<]*)</(?:t|v)>', r) for r in re.findall(r'<row[^>]*>(.*?)</row>', xml)[1:]]
m = pd.DataFrame([r[:4] for r in rows if len(r) >= 4], columns=['ym', 'debit', 'cash', 'credit'])
m = m.set_index(pd.PeriodIndex(m.ym, freq='M').to_timestamp('M')).drop(columns='ym').astype(float).sort_index()
m = m.shift(1)   # known one month later
g12 = m.debit.pct_change(12)
sig = {'12m growth': g12, '12m growth z (10y)': (g12 - g12.rolling(120, 36).mean()) / g12.rolling(120, 36).std(),
       'leverage debit / credits': m.debit / (m.cash + m.credit)}
cash = data.fred('DTB3').shift(1).resample('ME').last() / 1200   # FRED lag 1


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(x):
    def one(s):
        eq = (1 + s).cumprod()
        return (f"CAGR {(eq.iloc[-1] ** (12 / len(s)) - 1) * 100:+5.1f}% Shp {(s - cash.reindex(s.index)).mean() / s.std() * 12 ** .5:.2f}"
                f" DD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}%")
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    a = data.bars(tk, '1998-01-01').adj_close
    p = a.resample('ME').last()
    if a.index[-1] < a.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month (data ends mid-month): drop it
        p = p.iloc[:-1]
    nxt = p.pct_change().shift(-1)
    print(f"\n{tk} {p.index[0]:%Y-%m}..  [all | <=2021 | 2022+]")
    for lab, s in sig.items():
        s = s.reindex(p.index)
        out = []
        for h in (1, 3):
            d = pd.DataFrame({'x': s, 'y': p.shift(-h) / p - 1}).dropna()
            out.append(f"next {h}m t " + ' | '.join(f"{tstat(z.x, z.y) / h ** .5:+.1f}" for z in (d, d[:'2021'], d['2022':])))   # overlapping h-month windows: t / sqrt(h) (rough)
        print(f"  {lab:26s} " + '   '.join(out))
    for lab, on in (('buy-and-hold', pd.Series(True, p.index)), ('out when 12m growth > 40%', ~(g12.reindex(p.index) > .4)),
                    ('out when growth in top decile', ~(g12 > g12.expanding(60).quantile(.9)).reindex(p.index).fillna(False).astype(bool))):
        r = nxt.where(on, cash.reindex(p.index)).dropna()
        print(f"  {lab:30s} in {on.reindex(r.index).mean():4.0%} {show(r)}")
