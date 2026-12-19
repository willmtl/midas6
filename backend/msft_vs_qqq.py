"""How much of MSFT's swing moves is the market? And do MSFT's setups work better when QQQ is above its 200d average?
1. R^2 of MSFT returns on QQQ over non-overlapping 21d and 42d windows, by period.
2. MSFT setups split by QQQ above/below its 200d at the signal: mean% and win% from the next open at 5/10/20/42d.
3. Where MSFT and QQQ stand today. No costs.
Run: deck-stack exec backend -- python msft_vs_qqq.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

px = yf.download(["MSFT", "QQQ"], start="1999-01-01", auto_adjust=True, progress=False, group_by="ticker")
d = px["MSFT"].dropna()
q = px["QQQ"].Close.reindex(d.index)
o, c = d.Open.values, d.Close.values
n, ix = len(d), d.index

print("1. R^2 of MSFT on QQQ, non-overlapping windows")
for H in (21, 42):
    a, b = d.Close.iloc[::H].pct_change(), q.iloc[::H].pct_change()
    print(f"  {H}d " + "  ".join(f"{p}: {a[p[:4]:p[5:]].corr(b[p[:4]:p[5:]]) ** 2:.2f}" for p in ("1999-2005", "2006-2012", "2013-2019", "2020-2026"))
          + f"  beta since 2013 {a['2013':].cov(b['2013':]) / b['2013':].var():.2f}")


def edge(x):  # first day of each run where x holds
    return x & ~np.r_[False, x[:-1]]


qup = (q > q.rolling(200).mean()).values
dd = c / d.Close.rolling(252, min_periods=1).max().values - 1
above50 = c > d.Close.rolling(50).mean().values
gap = o / np.r_[np.nan, c[:-1]] - 1
ed = pd.read_pickle("dd_cache/.data/earn_MSFT.pkl")
ed = ed[ed["Reported EPS"].notna()]
# last close before the report: the day before if reported before noon, else the report day itself
last = np.array([ix.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") - 1 for ts in ed.index])
earn = np.zeros(n, bool)
earn[last[(last + 1 < n) & (last >= 0)] + 1] = True
pre = np.zeros(n, bool)
pre[last[last >= 10] - 10] = True
sig = {"random day": np.ones(n, bool),
       "10d before the report (pre-earnings run-up)": pre,
       "earnings gap up >= 5%": earn & (gap >= .05),
       "earnings gap down <= -5%": earn & (gap <= -.05),
       "drawdown hits -15%": edge(dd <= -.15),
       "drawdown <= -20%, reclaims 50d MA": edge(above50) & (dd <= -.2)}

print("\n2. MSFT setups by QQQ regime at the signal: n, then mean% / win% at 5, 10, 20, 42d from the next open")
for lab, s in sig.items():
    for reg, m in (("QQQ above 200d", qup), ("QQQ below 200d", ~qup)):
        I = [i for i in np.flatnonzero(s & m) if 200 <= i < n - 43]
        if I:
            print(f"  {lab:<44}{reg:<16}{len(I):>5}" + "".join(
                f"{np.mean(x := np.array([c[i + k] / o[i + 1] - 1 for i in I]) * 100):>8.1f}{(x > 0).mean() * 100:>5.0f}" for k in (5, 10, 20, 42)))

print(f"\n3. now {ix[-1].date()}: MSFT {c[-1]:.2f}, drawdown {dd[-1] * 100:.1f}%, vs 50d {(c[-1] / d.Close.tail(50).mean() - 1) * 100:+.1f}%, "
      f"vs 200d {(c[-1] / d.Close.tail(200).mean() - 1) * 100:+.1f}%; QQQ vs 200d {(q.iloc[-1] / q.tail(200).mean() - 1) * 100:+.1f}%, "
      f"QQQ drawdown {(q.iloc[-1] / q.tail(252).max() - 1) * 100:.1f}%; last report {ed.index[0].date()}")
