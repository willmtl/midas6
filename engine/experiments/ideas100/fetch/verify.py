import glob, os, pandas as pd
C = "engine/.cache"
def rng(s): return f"{s.min()} .. {s.max()}"
m = pd.read_parquet(f"{C}/polymarket_hist/markets.parquet"); print("PM markets", len(m), rng(m.end_date))
p = pd.concat([pd.read_parquet(f) for f in glob.glob(f"{C}/polymarket_hist/prices/*.parquet")])
print("PM prices", len(p), p.token.nunique(), "tokens", rng(pd.to_datetime(p.t, unit="s")))
for s in ["KXCPI","KXCPIYOY","KXCPICORE","KXCPICOREYOY","KXHIGHNY"]:
    e=pd.read_parquet(f"{C}/kalshi_hist/events_{s}.parquet"); mk=pd.read_parquet(f"{C}/kalshi_hist/markets_{s}.parquet"); c=pd.read_parquet(f"{C}/kalshi_hist/candles_{s}.parquet")
    print(s, len(e), "ev", len(mk), "mk", len(c), "candles", rng(pd.to_datetime(mk.close_time)))
d = pd.concat([pd.read_parquet(f) for f in glob.glob(f"{C}/deribit/options_trades/btc_opt_trades_*.parquet")])
print("Deribit", len(d), rng(d.time), "iv null", d.iv.isna().mean().round(3))
b = pd.read_parquet(f"{C}/binance_listings/listings.parquet"); print("Binance", len(b), rng(b.release_time))
