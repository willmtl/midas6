"""Swing trades: does the entry matter when the hold is 5, 10 or 21 trading days?
A rule fires on the day its condition turns on; buy the next open, sell at the close H days after the signal.
Per trade vs a random day at the same hold, and as an equal-weight portfolio of open positions (cash 0% when flat).
Same 68 large caps as dd_cause_study.py, 1999+. No costs.
Run: deck-stack exec backend -- python swing_entry.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

from exits import cols, exits, table

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
HOLDS = (5, 10, 21)
px = yf.download(ST + ["SPY"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
cal = px["SPY"].Close.dropna().index


def sortino(r, n):
    return (r.rolling(n).mean() / np.sqrt((r.clip(upper=0) ** 2).rolling(n).mean()) * 252 ** .5).values


def edge(x):  # first day of each run where x holds
    return x & ~np.r_[False, x[:-1]]


closes, ons = {}, {}
for t in ST:
    d = px[t].dropna()
    o, h, l, c = d.Open.values, d.High.values, d.Low.values, d.Close.values
    r, dc = d.Close.pct_change(), d.Close.diff()
    rsi = lambda n: (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=1 / n).mean() / (-dc.clip(upper=0)).ewm(alpha=1 / n).mean())).values
    rsi2, rsi14 = rsi(2), rsi(14)
    so, so21 = sortino(r, 63), sortino(r, 21)
    dd = c / d.Close.rolling(252, min_periods=1).max().values - 1
    up = c > d.Close.rolling(200).mean().values
    sp = px["SPY"].Close.reindex(d.index).values
    lag = lambda x: np.r_[np.full(252, np.nan), x[:-252]]
    mom = c / lag(c) - sp / lag(sp)  # 12m return vs SPY: is the stock a leader dip buyers chase?
    ibs = (c - l) / np.where(h > l, h - l, np.nan)  # close position in the day's range
    bb = (c - d.Close.rolling(20).mean().values) / d.Close.rolling(20).std().values  # Bollinger z
    stoch = (c - d.Low.rolling(5).min().values) / (d.High.rolling(5).max().values - d.Low.rolling(5).min().values) * 100
    down3 = (dc < 0).rolling(3).sum().values == 3
    z2 = (d.Close.pct_change(2) / (r.rolling(63).std() * 2 ** .5)).values  # 2-day move in units of the stock's own vol
    hc, ho = (o + h + l + c) / 4, np.empty(len(d))
    ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(d)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    closes[t] = (d.index, o, c, h, l)
    ons[t] = {"random day (every day)": np.ones(len(d), bool),
              "drawdown hits -15%": edge(dd <= -.15),
              "63d Sortino < -3": edge(so < -3),
              "21d Sortino crosses above 63d, 63d < -2": edge(so21 > so) & (so < -2),
              "daily HA turns green, drawdown <= -10%": edge(hc > ho) & (dd <= -.1),
              "RSI(2) < 10": edge(rsi2 < 10),
              "RSI(2) < 10, above 200d MA": edge((rsi2 < 10) & up),
              # fewer signals: slower RSI, or a more extreme RSI(2)
              "RSI(2) < 2, above 200d MA": edge((rsi2 < 2) & up),
              "RSI(14) < 30": edge(rsi14 < 30),
              "RSI(14) < 30, above 200d MA": edge((rsi14 < 30) & up),
              # momentum switch: only leaders (12m vs SPY > 0), or only laggards
              "RSI(2) < 2, above 200d, leader": edge((rsi2 < 2) & up & (mom > 0)),
              "RSI(2) < 2, above 200d, laggard": edge((rsi2 < 2) & up & (mom < 0)),
              "2d drop > 2 own sd, leader": edge((z2 < -2) & (mom > 0)),
              "2d drop > 2 own sd, laggard": edge((z2 < -2) & (mom < 0)),
              # other dip indicators, leaders above the 200d only
              "IBS < 0.1, above 200d, leader": edge((ibs < .1) & up & (mom > 0)),
              "Bollinger z < -2, above 200d, leader": edge((bb < -2) & up & (mom > 0)),
              "Stochastic(5) < 5, above 200d, leader": edge((stoch < 5) & up & (mom > 0)),
              "3 down closes, above 200d, leader": edge(down3 & up & (mom > 0))}


def portfolio(entries, H):
    S, N = np.zeros(len(cal)), np.zeros(len(cal))
    for t, i in entries:
        ix, o, c = closes[t][:3]
        g = cal.get_indexer(ix)
        b, e = i + 1, i + H
        S[g[b:e + 1]] += np.r_[c[b] / o[b] - 1, c[b + 1:e + 1] / c[b:e] - 1]
        N[g[b:e + 1]] += 1
    p = pd.Series(np.where(N > 0, S / np.maximum(N, 1), 0), cal).loc["1999":]
    eq = (1 + p).cumprod()
    return p.mean() / p.std() * 252 ** .5, (eq.iloc[-1] ** (252 / len(p)) - 1) * 100, (eq / eq.cummax().clip(lower=1) - 1).min() * 100, (N[-len(p):] > 0).mean() * 100


for H in HOLDS:
    print(f"\nhold {H}d{'':<37}{'n':>7}{'mean%':>7}{'med%':>6}{'win%':>6}{'p10%':>7}{'Sharpe':>8}{'ann%':>6}{'maxDD%':>8}{'inv%':>6}{'/stk/yr':>8}{'mean%10+':>9}  mean% 99-05 06-12 13-19 20-26")
    for lab in ons[ST[0]]:
        ent = [(t, i) for t in ST for i in np.flatnonzero(ons[t][lab])
               if 200 <= i < len(closes[t][0]) - H - 1 and closes[t][0][i] >= pd.Timestamp("1999-01-01")]
        x = np.array([closes[t][2][i + H] / closes[t][1][i + 1] - 1 for t, i in ent]) * 100
        sh, ann, mdd, inv = portfolio(ent, H)
        yr = np.array([closes[t][0][i].year for t, i in ent])
        late = x[yr >= 2010]
        per = "".join(f"{x[(yr >= a) & (yr <= a + 6)].mean():6.2f}" for a in (1999, 2006, 2013, 2020))
        print(f"{lab:<44}{len(x):>7}{x.mean():>7.2f}{np.median(x):>6.2f}{(x > 0).mean() * 100:>6.0f}{np.quantile(x, .1):>7.1f}"
              f"{sh:>8.2f}{ann:>6.1f}{mdd:>8.1f}{inv:>6.0f}{len(x) / len(ST) / ((cal[-1] - pd.Timestamp('1999-01-01')).days / 365.25):>8.1f}{late.mean():>9.2f}       {per}")

TS = (.05, .1, .2)
ex = [(lab, *exits(*closes[t][1:2], *closes[t][3:], i, 21, -.1, TS)) for lab in ons[ST[0]] for t in ST for i in np.flatnonzero(ons[t][lab])
      if 200 <= i < len(closes[t][0]) - 22 and closes[t][0][i] >= pd.Timestamp("1999-01-01")]
print("\nexits within 21d: best high median %, % hitting each target before a -10% low")
print(table(pd.DataFrame(ex, columns=["lab"] + cols(TS)), "lab", TS).to_string())

print("\nMSFT only, 5d hold: mean% (n) by period")
for lab in ["RSI(2) < 2, above 200d MA", "RSI(2) < 2, above 200d, leader", "RSI(2) < 2, above 200d, laggard"]:
    ix, o, c = closes["MSFT"][:3]
    I = [i for i in np.flatnonzero(ons["MSFT"][lab]) if 200 <= i < len(ix) - 6 and ix[i].year >= 1999]
    x, yr = np.array([c[i + 5] / o[i + 1] - 1 for i in I]) * 100, np.array([ix[i].year for i in I])
    print(f"{lab:<36}" + "".join(f"{x[(yr >= a) & (yr <= a + 6)].mean():7.2f} ({((yr >= a) & (yr <= a + 6)).sum():2})" for a in (1999, 2006, 2013, 2020)))
