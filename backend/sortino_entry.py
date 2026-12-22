"""Is buying a drawdown better than buying at random? And does buying when the trailing Sortino ratio is low work?
Sortino (63d, annualized) = mean daily return / downside deviation (root mean square of the negative returns) * sqrt(252).
Baselines: the 68 stocks equal-weight always invested, SPY, and a random day with a 126d hold.
Signal: Sortino first falls below a threshold (re-armed once it is back above 0); buy next open, hold 126d.
Each rule is run as an equal-weight portfolio of its open positions (cash 0% when flat), like dd_cause_study.py.
Run: deck-stack exec backend -- python sortino_entry.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()  # same 68 as dd_cause_study.py
HOLD = 126
px = yf.download(ST + ["SPY"], start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")
cal = px["SPY"].Close.dropna().index


def stats(lab, p):
    p = p.loc["1999":]
    eq = (1 + p).cumprod()
    print(f"{lab:<44}{p.mean() / p.std() * 252 ** .5:>7.2f}{(eq.iloc[-1] ** (252 / len(p)) - 1) * 100:>9.1f}"
          f"{p.std() * 252 ** .5 * 100:>9.1f}{(eq / eq.cummax().clip(lower=1) - 1).min() * 100:>8.1f}")


closes, sortino, fast, rows = {}, {}, {}, []
for t in ST:
    d = px[t].dropna()
    o, c = d.Open.values, d.Close.values
    r = d.Close.pct_change()
    so = (r.rolling(63).mean() / np.sqrt((r.clip(upper=0) ** 2).rolling(63).mean()) * 252 ** .5).values
    dd = (d.Close / d.Close.rolling(252, min_periods=1).max() - 1).values
    so21 = (r.rolling(21).mean() / np.sqrt((r.clip(upper=0) ** 2).rolling(21).mean()) * 252 ** .5).values
    closes[t], sortino[t], fast[t] = (d.index, o, c), so, so21
    for i in range(300, len(d) - HOLD - 1, 5):  # every 5th day: Sortino level vs the next 126d
        if d.index[i] >= pd.Timestamp("1999-01-01"):
            rows.append((t, d.index[i], so[i], dd[i], c[i + HOLD] / o[i + 1] - 1))
s = pd.DataFrame(rows, columns=["t", "date", "sortino", "dd", "ret"])

print(f"{'portfolio, 1999+':<44}{'Sharpe':>7}{'ann ret%':>9}{'ann vol%':>9}{'maxDD%':>8}")
rets = pd.DataFrame({t: px[t].Close for t in ST}).reindex(cal).pct_change()
stats("equal-weight all 68, always invested", rets.mean(axis=1).fillna(0))
stats("SPY buy and hold", px["SPY"].Close.reindex(cal).pct_change().fillna(0))


def portfolio(entries):  # entries: (ticker, signal index); buy the next open, sell HOLD days after the signal
    S, N = np.zeros(len(cal)), np.zeros(len(cal))
    for t, i in entries:
        ix, o, c = closes[t]
        g = cal.get_indexer(ix)
        b, e = i + 1, i + HOLD
        S[g[b:e + 1]] += np.r_[c[b] / o[b] - 1, c[b + 1:e + 1] / c[b:e] - 1]
        N[g[b:e + 1]] += 1
    return pd.Series(np.where(N > 0, S / np.maximum(N, 1), 0), cal)


def first_cross(t, cond):  # first day cond holds, re-armed once the 63d Sortino is back above 0
    ix, so, out, armed = closes[t][0], sortino[t], [], True
    for i in range(300, len(ix) - HOLD - 1):
        hit = cond(t, i)
        armed |= so[i] > 0 and not hit  # re-arm only on a day the condition is off
        if armed and hit and ix[i] >= pd.Timestamp("1999-01-01"):
            out.append((t, i)); armed = False
    return out


dds = {t: (px[t].Close.dropna() / px[t].Close.dropna().rolling(252, min_periods=1).max() - 1).values for t in ST}
rules = {"Sortino 63d < -2": lambda t, i: sortino[t][i] < -2, "Sortino 63d < -3": lambda t, i: sortino[t][i] < -3,
         "Sortino 63d < -4": lambda t, i: sortino[t][i] < -4, "drawdown <= -15% (re-armed at Sortino > 0)": lambda t, i: dds[t][i] <= -.15,
         "drawdown <= -15% and Sortino < -3": lambda t, i: dds[t][i] <= -.15 and sortino[t][i] < -3,
         # crossovers: Sortino recovers after a deep low, or the 21d Sortino crosses above the 63d while the 63d is low
         "63d Sortino back above 0 after < -3": lambda t, i: sortino[t][i] > 0 >= sortino[t][i - 1] and np.nanmin(sortino[t][i - 63:i]) < -3,
         "63d Sortino back above -1 after < -3": lambda t, i: sortino[t][i] > -1 >= sortino[t][i - 1] and np.nanmin(sortino[t][i - 63:i]) < -3,
         "21d Sortino crosses above 63d, 63d < -2": lambda t, i: fast[t][i] > sortino[t][i] and fast[t][i - 1] <= sortino[t][i - 1] and sortino[t][i] < -2}
trades = {}
for lab, cond in rules.items():
    ent = [x for t in ST for x in first_cross(t, cond)]
    trades[lab] = [closes[t][2][i + HOLD] / closes[t][1][i + 1] - 1 for t, i in ent]
    stats(f"{lab} ({len(ent)} trades)", portfolio(ent))

print(f"\nper trade, {HOLD}d hold from next open: mean% / median% / win% / p10%")
f = lambda x: f"{np.mean(x)*100:6.1f} {np.median(x)*100:6.1f} {np.mean(np.array(x) > 0)*100:5.0f} {np.quantile(x, .1)*100:7.1f}"
print(f"{'random day (every 5th day)':<44}{f(s.ret.values)}")
for lab, x in trades.items():
    print(f"{lab:<44}{f(x)}")

print(f"\nevery 5th day, by 63d Sortino level: next {HOLD}d")
print(s.groupby(pd.cut(s.sortino, [-99, -4, -3, -2, -1, 0, 1, 2, 3, 99])).ret.agg(
    n="size", mean=lambda x: x.mean() * 100, med=lambda x: x.median() * 100, win=lambda x: (x > 0).mean() * 100,
    p10=lambda x: x.quantile(.1) * 100).round(1).to_string())
