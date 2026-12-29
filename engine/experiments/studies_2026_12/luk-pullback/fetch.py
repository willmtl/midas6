"""Daily split/dividend-adjusted OHLCV for the repo's S&P 1500 lists via yfinance -> one parquet per batch.
usage: fetch.py <midas6 checkout> <out dir>"""
import sys, os, time, pandas as pd, yfinance as yf
R, O = sys.argv[1] + "/engine/experiments/swing_cluster/", sys.argv[2]
L = sorted({t.replace(".", "-") for f in ("spx_list.txt", "sp400.txt", "sp600.txt") for t in open(R + f).read().split()})
X = "QQQ SPY IWM SMH NVDA TSLA PLTR SNDK CRWV COIN MSTR IONQ ARM MRVL DELL GLW HOOD APP RKLB ASTS OKLO SMCI BABA TSM ASML SHOP SE NET SNOW DDOG CRWD ROKU ZM MRNA BNTX AFRM UPST CVNA".split()
L = sorted(set(L) | set(X))
for i in range(0, len(L), 100):
    f = f"{O}/b{i:04d}.parquet"
    if os.path.exists(f): continue
    d = yf.download(L[i:i+100], start="2009-01-01", auto_adjust=False, progress=False, threads=4, group_by="ticker")
    s = d.stack(level=0, future_stack=True).dropna(subset=["Close"]).reset_index()
    s.columns = [str(c).lower().replace(" ", "") for c in s.columns]
    print(i, s.ticker.nunique(), len(s), flush=True)
    if s.ticker.nunique() > 50 or i + 100 > len(L): s.to_parquet(f)
    time.sleep(2)
