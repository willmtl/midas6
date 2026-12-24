"""Do large caps that beat their sector ETF keep beating it? Monthly, 1999+, the 68 stocks of dd_cause_study.py.
Each month-end: relative strength = stock return - sector ETF return over a lookback; stocks ranked into quintiles that month.
Forward: next 1m / 6m return vs the sector ETF. Then today's ranking.
Run: deck-stack exec backend -- python rs_sector.py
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
ST = list(SEC_OF)
m = yf.download(ST + list(SECTOR), start="1998-01-01", auto_adjust=True, progress=False)["Close"].resample("ME").last()
m = m[m.index < pd.Timestamp.today().normalize()]   # drop the unfinished current month: its partial return is not a month
rel = lambda ret: ret[ST] - ret[[SEC_OF[t] for t in ST]].values  # stock minus its sector ETF
LOOK = {"1m": (1, 0), "3m": (3, 0), "6m": (6, 0), "12m skip last 1m": (12, 1)}
f1, f6 = rel(m.shift(-1) / m - 1), rel(m.shift(-6) / m - 1)

print("forward return vs sector ETF by relative-strength quintile (Q5 = beat its sector most), monthly 2000+")
for name, (a, b) in LOOK.items():
    q = rel(m.shift(b) / m.shift(a) - 1).rank(axis=1, pct=True).mul(5).apply(lambda x: x.clip(upper=4.999) // 1 + 1)
    s = pd.DataFrame({"q": q.stack(), "f1": f1.stack(), "f6": f6.stack()}).loc["2000":]
    t = s.groupby("q")[["f1", "f6"]].mean().mul(100).round(2)
    spread = s[s.q == 5].groupby(level=0).f1.mean() - s[s.q == 1].groupby(level=0).f1.mean()
    print(f"\n{name}: Q5-Q1 1m spread {spread.mean()*100:.2f}pp, positive in {(spread > 0).mean()*100:.0f}% of {len(spread)} months")
    print(t.T.rename(index={"f1": "next 1m %", "f6": "next 6m %"}).to_string())

now = pd.DataFrame({n: rel(m.shift(b) / m.shift(a) - 1).iloc[-1] * 100 for n, (a, b) in LOOK.items()})
now.insert(0, "sector", [SEC_OF[t] for t in now.index])
print(f"\nnow ({m.index[-1].date()}, last complete month): return vs sector %, sorted by 12m skip last 1m")
print(now.sort_values("12m skip last 1m", ascending=False).round(1).to_string())

# beat the sector for 6 months, then lost ground last month: does the lead come back?
r6, r1 = rel(m.shift(1) / m.shift(6) - 1), rel(m / m.shift(1) - 1)  # 6m ending a month ago, last month
s = pd.DataFrame({"r6": r6.stack(), "r1": r1.stack(), "f1": f1.stack(), "f6": f6.stack()}).loc["2000":]
print("\nled sector over prior 6m (ending a month ago), then last month vs sector: next 1m / 6m vs sector %")
for lab, cond in [("all", s.r6.notna()), ("led >+15%, any last month", s.r6 > .15),
                  ("led >+15%, last month > -3%", (s.r6 > .15) & (s.r1 > -.03)),
                  ("led >+15%, last month -3..-8%", (s.r6 > .15) & s.r1.between(-.08, -.03)),
                  ("led >+15%, last month < -8%", (s.r6 > .15) & (s.r1 < -.08)),
                  ("lagged <-15%, last month < -8%", (s.r6 < -.15) & (s.r1 < -.08))]:
    q = s[cond]
    print(f"{lab:<34} n {len(q):>5}  next 1m {q.f1.mean()*100:5.2f} (win {(q.f1 > 0).mean()*100:3.0f}%)"
          f"  next 6m {q.f6.mean()*100:5.2f} (win {(q.f6 > 0).mean()*100:3.0f}%, p10 {q.f6.quantile(.1)*100:6.1f})")
print("MSFT now: prior 6m", round(r6.MSFT.iloc[-1] * 100, 1), "last month", round(r1.MSFT.iloc[-1] * 100, 1))
