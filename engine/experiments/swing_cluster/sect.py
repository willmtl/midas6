"""Sector group moves. (1) up/down capture of sector ETFs vs SPY. (2) sector washout = share of a sector's names with RSI14 < 25;
sector-alone (SPY breadth low) vs market-wide. (3) sector rally = share of names up >= 4% that day. Outcomes: sector ETF vs SPY 21/63d; crashed names +10%/63d."""
import pandas as pd, numpy as np, yfinance as yf
ETF = {"Information Technology": "XLK", "Financials": "XLF", "Energy": "XLE", "Health Care": "XLV", "Consumer Discretionary": "XLY",
       "Consumer Staples": "XLP", "Industrials": "XLI", "Materials": "XLB", "Utilities": "XLU", "Real Estate": "XLRE", "Communication Services": "XLC"}
ex = yf.download(list(ETF.values()) + ["SPY"], start="2007-01-01", auto_adjust=True, progress=False)
EO, EC = ex["Open"], ex["Close"]
sec = pd.read_csv("sectors.csv", index_col=0).sector
px1 = pd.read_pickle("clus_px.pkl"); px2 = pd.read_pickle("cap_px.pkl")
L1, L2 = set(px1.columns.get_level_values(0)), set(px2.columns.get_level_values(0))
days = EC.SPY.dropna().index; days = days[days >= "2008-01-01"]
def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1/n).mean(); v = (-d.clip(upper=0)).ewm(alpha=1/n).mean(); return 100 - 100/(1+u/v)
R, RS, DD, O, H, C = {}, {}, {}, {}, {}, {}
for tk in sec.index:
    if tk not in L1 and tk not in L2: continue
    b = (px1[tk] if tk in L1 else px2[tk]).dropna()
    if len(b) < 300: continue
    b = b.reindex(days)
    R[tk] = b.Close.pct_change(fill_method=None); RS[tk] = rsi(b.Close.ffill()).where(b.Close.notna()); DD[tk] = b.Close / b.Close.rolling(252, min_periods=60).max() - 1
    O[tk], H[tk], C[tk] = b.Open.values, b.High.values, b.Close.values
R, RS, DD = pd.DataFrame(R), pd.DataFrame(RS), pd.DataFrame(DD)
pd.to_pickle(dict(R=R, RS=RS, DD=DD, O=O, H=H, C=C, EO=EO, EC=EC, days=days), "sect_data.pkl")
print("names", R.shape[1])
# (1) capture
sr = EC.pct_change().reindex(days)
print("\n(1) sector ETF on SPY up / down days (avg move ratio), 2008+ (XLRE 2015+, XLC 2018+)")
up, dn = sr.SPY > 0, sr.SPY < 0
for s, e in ETF.items():
    x = sr[e]; ok = x.notna()
    print(f"  {e:5s} {s:24s} up-capture {x[up&ok].mean()/sr.SPY[up&ok].mean():4.2f}  down-capture {x[dn&ok].mean()/sr.SPY[dn&ok].mean():4.2f}  "
          f"on SPY -2% days {100*x[(sr.SPY<-.02)&ok].mean():+5.2f}%  on SPY +2% days {100*x[(sr.SPY>.02)&ok].mean():+5.2f}%")
