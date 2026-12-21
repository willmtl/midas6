"""Crash-bounce scanner: the playbook of docs/swing_research.md on the latest daily closes (yfinance).

drop = close vs its 252-day high close. Buy at the next open; target +10% (+20% from -40%), stop -20%, sell after 21 sessions.
  -20% to -40%: 2nd dip below RSI 35 (lower close, RSI not lower), then RSI back above 35 on a 4%+ close-to-close day
  -40% to -50%: same at RSI 30
  -50% or more: RSI first below 25
  SPY/QQQ -30% or more: 2nd dip below RSI 30
WATCH = a 2nd-dip divergence in the last 10 sessions, still waiting for the 4%+ day (check near 15:50).
Not checked here: the stock's own IV at the 2nd dip (better when it is not lower than at the 1st dip).
Usage: python swing_scanner.py [days back to list, default 5]
"""
import sys
import numpy as np, pandas as pd, yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()

up = lambda x, L: (x > L) & (np.r_[np.nan, x[:-1]] <= L)
within = lambda x, k: pd.Series(x).rolling(k, min_periods=1).max().values > 0


def rsi(C, n=14):
    d = C.diff()
    return (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean())).values


def div2(c, rs, L):
    """2nd dip below L: an earlier dip 5-30 sessions ago, lower close now, RSI not lower"""
    s = lambda x: pd.Series(np.where(rs <= L, x, np.nan)).shift(5).rolling(25, min_periods=1)
    return (rs <= L) & (c < s(c).min().values) & (rs >= s(rs).min().values)


def scan(t, C, back):
    c, rs = C.values, rsi(C)
    dd = c / C.rolling(252, min_periods=1).max().values - 1
    ret = c / np.r_[np.nan, c[:-1]] - 1
    if t in ("SPY", "QQQ"):
        e = pd.Series(np.where(rs <= 30, 1., np.nan)).shift(5).rolling(25, min_periods=1).count().values > 0   # earlier dip 5-30 sessions ago
        rules = {"BUY 2nd dip < 30": (dd <= -.3) & e & (rs < 30) & (np.r_[np.nan, rs[:-1]] >= 30)}
        watch = np.zeros(len(c), bool)
    else:
        d35, d30 = div2(c, rs, 35), div2(c, rs, 30)
        rules = {"BUY 2nd dip < 35 + 4% day": (dd <= -.2) & (dd > -.4) & within(d35, 10) & up(rs, 35) & (ret >= .04),
                 "BUY 2nd dip < 30 + 4% day": (dd <= -.4) & (dd > -.5) & within(d30, 10) & up(rs, 30) & (ret >= .04),
                 "BUY RSI first < 25": (dd <= -.5) & (rs < 25) & (np.r_[np.nan, rs[:-1]] >= 25)}
        watch = (dd <= -.2) & np.where(dd > -.4, within(d35, 10) & (rs <= 35), within(d30, 10) & (rs <= 30))
    out = [(C.index[i].date(), t, k, dd[i], rs[i], ret[i]) for k, m in rules.items() for i in np.flatnonzero(m[-back:]) + len(c) - back]
    if watch[-1]:
        out.append((C.index[-1].date(), t, "WATCH 2nd dip, waiting for 4% day", dd[-1], rs[-1], ret[-1]))
    return out


if __name__ == "__main__":
    back = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    px = yf.download(ST + ["SPY", "QQQ"], period="2y", auto_adjust=True, progress=False, group_by="ticker")
    rows = [r for t in ST + ["SPY", "QQQ"] for r in scan(t, px[t].Close.dropna(), back)]
    print(f"last close {px.index[-1].date()}")
    if not rows:
        print("nothing firing")
    for d, t, k, dd, r, x in sorted(rows):
        print(f"{d}  {t:<6} {k:<36} drop {dd:+.0%}  RSI {r:4.1f}  day {x:+.1%}")
