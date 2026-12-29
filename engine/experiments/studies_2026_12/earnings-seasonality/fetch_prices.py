"""Yahoo daily bars for beat_record_4pct_rule.py. Usage: python fetch_prices.py <ticker list file> <out.parquet>  (first 600 names + SPY, QQQ and foreign names in the 4% rule's saved trades)"""
import sys
import pandas as pd, yfinance as yf
tk = [t for t in open(sys.argv[1]).read().split()][:600] + ["SPY", "QQQ", "ASML", "WYNN", "TSM", "AAL", "JD", "BABA", "SHOP", "SE", "SPOT", "PDD", "XPEV"]
tk, o = list(dict.fromkeys(tk)), []
for i in range(0, len(tk), 100):
    p = yf.download(tk[i:i + 100], start="2004-01-01", progress=False, auto_adjust=True, group_by="ticker").stack(level=0, future_stack=True).dropna(subset=["Close"])
    p.index.names = ["d", "t"]; o.append(p.reset_index())
pd.concat(o).drop_duplicates(["d", "t"]).to_parquet(sys.argv[2])
