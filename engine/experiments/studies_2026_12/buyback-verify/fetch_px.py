"""Yahoo daily bars (split-adjusted, not dividend-adjusted) for Test B events + SPY + sector ETFs, cached per ticker. No SEC requests."""
import pandas as pd, yfinance as yf, pathlib, sys
C = pathlib.Path('engine/experiments/buyback_verify/cache/px'); C.mkdir(parents=True, exist_ok=True)
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv')
S = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc'])
T = sorted(set(S.ticker) | {'SPY', 'SMH', 'XLK', 'XLV', 'XLF', 'XLE', 'XLY', 'XLC', 'XLP', 'XLI', 'XLU', 'XLB'})
T = [t for t in T if not (C / f'{t}.parquet').exists()]
for i in range(0, len(T), 50):
    b = T[i:i + 50]
    d = yf.download([t.replace('.', '-') for t in b], start='2016-06-01', end='2026-12-29', auto_adjust=False, actions=True, group_by='ticker', threads=4, progress=False)
    for t in b:
        try:
            x = d[t.replace('.', '-')].dropna(subset=['Close'])
        except KeyError:
            continue
        if len(x): x.to_parquet(C / f'{t}.parquet')
    print(i + len(b), 'of', len(T), 'saved', len(list(C.glob('*.parquet'))), flush=True)
