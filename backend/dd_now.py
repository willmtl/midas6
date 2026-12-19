"""Current drawdowns: which large caps are >=15% below their 252d high today, and is the drop market, sector or company?
Same classification as dd_cause_study.py (beta x SPY / beta x sector ETF explains >= half of the drop).
Run: deck-stack exec backend -- python dd_now.py
"""
import pandas as pd
import yfinance as yf

SECTOR = {  # same mapping as dd_cause_study.py
    "XLK": "AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO",
    "XLY": "AMZN TSLA HD MCD NKE SBUX LOW TGT F GM NFLX DIS CMCSA",
    "XLF": "BRK-B JPM GS MS BAC C WFC AXP",
    "XLV": "UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS",
    "XLE": "XOM CVX", "XLP": "PG KO PEP COST WMT", "XLI": "BA CAT GE MMM HON LMT RTX UPS", "IYZ": "T VZ",
}
SEC_OF = {t: e for e, ts in SECTOR.items() for t in ts.split()}
c = yf.download(list(SEC_OF) + list(SECTOR) + ["SPY", "QQQ"], period="3y", auto_adjust=True, progress=False)["Close"].dropna(how="all")
r = c.pct_change()
w = c.iloc[-252:]
last = c.index[-1]
print(f"as of {last.date()}: SPY {c.SPY.iloc[-1] / w.SPY.max() - 1:.1%} from 52w high, QQQ {c.QQQ.iloc[-1] / w.QQQ.max() - 1:.1%}")
for e in SECTOR:
    print(f"  {e} {c[e].iloc[-1] / w[e].max() - 1:.1%}", end="")
print()

rows = []
for t, e in SEC_OF.items():
    h = w[t].idxmax()
    drop = c[t].iloc[-1] / c.at[h, t] - 1
    if drop > -.15:
        continue
    rr = r.iloc[-252:]
    bm = rr[t].cov(rr.SPY) / rr.SPY.var()
    bs = rr[t].cov(rr[e]) / rr[e].var()
    mkt = bm * (c.SPY.iloc[-1] / c.at[h, "SPY"] - 1)
    sct = bs * (c[e].iloc[-1] / c.at[h, e] - 1)
    rr20 = rr.tail(20)
    b20 = rr20[t].cov(rr20.SPY) / rr20.SPY.var()
    rel = (c[t].iloc[-1] / c[t].iloc[-21] - c[e].iloc[-1] / c[e].iloc[-21]) * 100  # 20d return vs sector ETF
    cause = "market" if mkt / drop >= .5 else "sector" if sct / drop >= .5 else "company"
    since = w[t].index[(w[t] / w[t].cummax() - 1 <= -.15) & (w.index > h)][0]  # first close -15% after the high
    rows.append((t, e, h.date(), since.date(), drop * 100, bm, mkt * 100, sct * 100, cause, b20, rel))
df = pd.DataFrame(rows, columns=["t", "sector", "high", "-15% since", "drop%", "beta", "mkt part%", "sector part%", "cause", "beta20", "vs sector 20d%"])
print(df.sort_values(["cause", "drop%"]).round(1).to_string(index=False))
print("\n" + df.cause.value_counts().to_string())
