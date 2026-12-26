"""Japanese government bond constant-maturity yields (Ministry of Finance, daily, 1974 ->) for idea 34, 2026-12-26.
-> engine/.cache/jgb/jgbcme_<fetch date>.parquet (history file + current-month file merged).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/fetch_jgb.py"""
import io, os, datetime as dt, urllib.request
import pandas as pd
os.makedirs('engine/.cache/jgb', exist_ok=True)
B = 'https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/'
parts = []
for u in (B + 'historical/jgbcme_all.csv', B + 'jgbcme.csv'):
    raw = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read()
    d = pd.read_csv(io.BytesIO(raw), skiprows=1, na_values='-', encoding='shift_jis', encoding_errors='replace')
    d['Date'] = pd.to_datetime(d['Date'], errors='coerce'); parts.append(d.dropna(subset=['Date']))
df = pd.concat(parts).drop_duplicates('Date', keep='last').set_index('Date').sort_index().apply(pd.to_numeric, errors='coerce')
out = f"engine/.cache/jgb/jgbcme_{dt.date.today():%Y%m%d}.parquet"
df.to_parquet(out); print(out, df.shape, df.index.min(), df.index.max()); print(df['10Y'].tail(5))
