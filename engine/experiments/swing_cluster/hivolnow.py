import pandas as pd, yfinance as yf
from swing_scanner import scan
from hivol_u import U
px = yf.download(U, start="2023-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
for tk in U:
    try: b = px[tk].dropna()
    except KeyError: continue
    vr = b.Volume / b.Volume.rolling(50).mean().shift()
    if len(b) < 120: continue
    for d, _, k, dd, r, x in scan(tk, b.Close, len(b)):
        if d >= b.index[-8].date(): print(tk, d, k[:60], f"dd {100*dd:.0f}%", f"vol {vr.loc[pd.Timestamp(d)]:.2f}x")
