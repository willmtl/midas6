"""Matrix panel for the portfolio tests. usage: panel.py <px dir> <sp500 repo> <midas6 checkout> <out .npz>"""
import sys, glob, numpy as np, pandas as pd
PX, SP, MI, OUT = sys.argv[1:5]
D = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(PX + "/*.parquet"))]).drop_duplicates(["date", "ticker"])
D = D[(D.date < "2026-12-28") & (D[["open", "high", "low", "close", "adjclose"]] > 0).all(axis=1)]
days = D[D.ticker == "SPY"].date.sort_values().values
H = pd.read_csv(SP + "/S&P 500 Historical Components.csv", parse_dates=["date"]).set_index("date").tickers.str.replace(".", "-").str.split(",")
allm = sorted({t for s in H[H.index >= "2008-01-01"] for t in s})
ETF = "QQQ SPY IWM BIL TQQQ QLD SMH".split(); have = set(D.ticker.unique()); WIDE = len(sys.argv) > 5; T = sorted(have - set(ETF) - set('SOXX XLK XLC XLY XLP XLE XLF XLV XLI XLB XLRE XLU'.split())) if WIDE else [t for t in allm if t in have]
W = {k: D[D.ticker.isin(T + ETF)].pivot(index="date", columns="ticker", values=k).reindex(days) for k in ("open", "high", "low", "close", "adjclose", "volume")}
m = W["adjclose"] / W["close"]; o, h, l, c = [W[k] * m for k in ("open", "high", "low", "close")]
dv = (W["close"] * W["volume"]).rolling(50, min_periods=40).median()
col = pd.Index(T); mem = np.zeros((len(days), len(T)), bool); cov = []
ix = np.searchsorted(H.index.values, days, side="right") - 1; cache = {}
for i, j in enumerate(ix):
    if j not in cache: s = H.iloc[j]; cache[j] = (col.isin(s), len(s))
    mem[i] = c[T].iloc[i].notna() if WIDE else cache[j][0]; cov.append((mem[i] & c[T].iloc[i].notna().values).sum() / cache[j][1])
print("share of index members with prices, by year:", pd.Series(cov, index=pd.DatetimeIndex(days)).groupby(lambda x: x.year).mean().round(3).to_dict())
sec = pd.read_csv(MI + "/engine/experiments/swing_cluster/sectors.csv", index_col=0).sector.to_dict()
cur = pd.read_csv(SP + "/S&P 500 Current Components.csv"); sec.update(dict(zip(cur.Symbol.str.replace(".", "-"), cur["GICS Sector"])))
S = np.array([sec.get(t, "") for t in T]); print("names", len(T), "without a sector", (S == "").sum(), sorted(set(S)))
np.savez_compressed(OUT, days=days, T=np.array(T), sec=S, mem=mem, dv=dv[T].values, **{k: x[T].values for k, x in zip("ohlc", (o, h, l, c))},
                    etf=np.array(ETF), eo=o[ETF].values, ec=c[ETF].values)
