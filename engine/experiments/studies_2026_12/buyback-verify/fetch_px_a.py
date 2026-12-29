"""Yahoo daily bars + splits for the 4% rule names."""
import pandas as pd, yfinance as yf, pathlib
C = pathlib.Path('engine/experiments/buyback_verify/cache/pxa'); C.mkdir(parents=True, exist_ok=True)
p = pd.read_csv('engine/reports/swing_borrow_split_rows.csv'); AL = {'FB_old': 'META', 'FISV_old': 'FISV', 'FI': 'FISV', 'CHK': 'EXE'}
T = sorted({AL.get(t, t) for t in p[p.entry == 'pullback10'].t})
d = yf.download(T, start='2015-06-01', end='2026-12-29', auto_adjust=False, actions=True, group_by='ticker', threads=4, progress=False)
for t in T:
    x = d[t].dropna(subset=['Close'])
    if not len(x) or 'Stock Splits' not in x: print(t, 'no data'); continue
    if len(x): x.to_parquet(C / f'{t}.parquet')
    s = x['Stock Splits']; s = s[s > 0]
    print(t, len(x), x.index[0].date() if len(x) else None, {str(k.date()): round(v, 4) for k, v in s.items()})
