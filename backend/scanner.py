"""Daily dip scanner (weak_combo.py rules): when QQQ is weak (below its 200d average or 10%+ off its 252d high), list the
68 large caps whose RSI(2) closed under 5 today for the first time (edge). Buy the next open, lowest RSI first, max 5
positions (idle cash in SPY); sell at the 50d average clipped to +10..30% (fixed +15% tested best but is a lucky pick)
or the close 42 sessions after entry; stop: sell at the close if 15% below the fill (drawdown.py).
Optional 120 DTE ATM call, 2-4% of the account: skip if IV > .50 and QQQ is 20%+ off its high (leaps_bounce_best.py).
Run after the close: deck-stack exec backend -- python scanner.py
"""
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
c = yf.download(ST + ["QQQ"], period="2y", auto_adjust=True, progress=False).Close.dropna(how="all")
q = c.QQQ.dropna()
ma200, off = q.rolling(200).mean().iloc[-1], q.iloc[-1] / q.iloc[-252:].max() - 1
weak = q.iloc[-1] < ma200 or off <= -.1
print(f"{q.index[-1].date()}  QQQ {q.iloc[-1]:.2f}  200d {ma200:.2f}  off 252d high {off:+.1%}  -> {'WEAK: dip rules on' if weak else 'not weak: no new trades'}")

dc = c[ST].diff()
rsi = 100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=.5).mean() / (-dc.clip(upper=0)).ewm(alpha=.5).mean())
now, prev = rsi.iloc[-1], rsi.iloc[-2]
sig = now[(now < 5) & (prev >= 5)].sort_values()
if weak and len(sig):
    print("\nbuy next open (lowest RSI first, fill free slots of 5):")
    for t, r in sig.items():
        tg = min(max(c[t].iloc[-50:].mean() / c[t].iloc[-1] - 1, .1), .3)   # back to the 50d avg, 10-30% (target_rules.py)
        print(f"  {t:6} RSI(2) {r:4.1f}  close {c[t].iloc[-1]:8.2f}  target +{tg:.0%} of fill, stop close -15%, else sell close of session 42")
    print(f"\ncalls: {'skip if ATM IV > .50 (QQQ 20%+ off high)' if off <= -.2 else 'OK, 120 DTE ATM, 2-4% of account each'}")
elif weak:
    print("no new RSI(2) < 5 signals today")
print("\nunder 5 but not first day (already signalled): " + (" ".join(now[(now < 5) & (prev < 5)].index) or "none"))
