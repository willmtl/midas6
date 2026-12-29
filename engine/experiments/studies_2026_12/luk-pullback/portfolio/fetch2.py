"""Prices for past S&P 500 members (2009+) that the first download lacks. usage: fetch2.py <sp500 repo> <px dir>"""
import sys, glob, time, pandas as pd, yfinance as yf
iv = pd.read_csv(sys.argv[1] + "/S&P 500 Ticker Intervals.csv", keep_default_na=False)
iv["e"] = pd.to_datetime(iv.end_date.replace("", "2099-01-01"))
need = {t.replace(".", "-") for t in iv[iv.e >= "2009-06-01"].ticker} | set("TQQQ QLD BIL XLK XLC XLY XLP XLE XLF XLV XLI XLB XLRE XLU SOXX".split())
have = set().union(*[set(pd.read_parquet(f, columns=["ticker"]).ticker.unique()) for f in glob.glob(sys.argv[2] + "/*.parquet")])
L = sorted(need - have); print("members since 2009", len(need), "to fetch", len(L), flush=True); got = []
for i in range(0, len(L), 60):
    d = yf.download(L[i:i+60], start="2009-01-01", auto_adjust=False, progress=False, threads=8, group_by="ticker")
    s = d.stack(level=0, future_stack=True).dropna(subset=["Close"]).reset_index(); s.columns = [str(c).lower().replace(" ", "") for c in s.columns]
    s.to_parquet(f"{sys.argv[2]}/m{i:04d}.parquet"); got += list(s.ticker.unique()); print(i, s.ticker.nunique(), flush=True)
print("no price data:", len(set(L) - set(got)), sorted(set(L) - set(got)))
