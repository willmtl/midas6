"""Big swing moves: which setups give +10% to +40% within 1-2 months on large caps, more often than a random day?
Signal on the day, buy the next open. Per trade: return at 21 and 42 days, odds of >= +10% / +20% / <= -10% at 42 days,
odds the high reaches +20% within 42 days, and a bracket: +20% target / -10% stop / exit at 42 days (stop first if both
hit the same day; a gap through either level fills at the open). Same 68 large caps, 1999+. No costs.
Earnings dates: dd_signals.py cache. Run: deck-stack exec backend -- python big_moves.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

from exits import cols, exits, table

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
CACHE = "dd_cache/.data"
H, TP, SL = 42, .20, -.10
px = yf.download(ST, start="1997-06-01", auto_adjust=True, progress=False, group_by="ticker")


def edge(x):  # first day of each run where x holds
    return x & ~np.r_[False, x[:-1]]


rows, now = [], []
for t in ST:
    d = px[t].dropna()
    ix, C, n = d.index, d.Close, len(d)
    o, h, l, c, v = d.Open.values, d.High.values, d.Low.values, C.values, d.Volume.values
    prev = np.r_[np.nan, c[:-1]]
    gap = o / prev - 1
    hi252 = C.rolling(252).max().values
    dd = c / C.rolling(252, min_periods=1).max().values - 1
    ma50, ma200 = C.rolling(50).mean().values, C.rolling(200).mean().values
    r63 = c / np.r_[np.full(63, np.nan), c[:-63]] - 1
    vol63 = (C.pct_change().rolling(63).std() * 252 ** .5).values
    vol50 = d.Volume.rolling(50).mean().shift(1).values
    m20, s20 = C.rolling(20).mean(), C.rolling(20).std()
    bw = s20 / m20
    narrow = np.r_[False, (bw <= bw.rolling(126).min() * 1.1).values[:-1]]  # yesterday's bands near their 6-month narrowest
    newhi = c >= hi252
    last = pd.Series(np.where(newhi, np.arange(n), np.nan)).ffill().shift(1).values
    earn = np.zeros(n, bool)
    ed = pd.read_pickle(f"{CACHE}/earn_{t}.pkl")
    if ed is not None:
        # reaction day: the day after the last close before the report (before noon: the report day itself)
        p = [ix.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") for ts in
             ed[ed["Reported EPS"].notna()].index]
        earn[[k for k in p if 0 < k < n]] = True
    sig = {"random day": np.ones(n, bool),
           "earnings gap up >= 5%": earn & (gap >= .05),
           "earnings gap up >= 5%, closes above open": earn & (gap >= .05) & (c > o),
           "earnings gap up >= 10%": earn & (gap >= .10),
           "earnings gap down <= -5%": earn & (gap <= -.05),
           "no earnings, gap up >= 4% on 3x volume": ~earn & (gap >= .04) & (v >= 3 * vol50),
           "first 52w high in 6 months": newhi & (np.arange(n) - last > 126),
           "3m return > 30% at a 52w high": edge((r63 > .3) & newhi),
           "drawdown <= -30%, reclaims 50d MA": edge(c > ma50) & (dd <= -.3),
           "drawdown <= -40%, reclaims 50d MA": edge(c > ma50) & (dd <= -.4),
           "narrow bands, closes above upper band": edge(c > (m20 + 2 * s20).values) & narrow,
           "golden cross 50/200": edge(ma50 > ma200)}
    for lab, s in sig.items():
        for i in np.flatnonzero(s):
            if lab != "random day" and i >= n - 10:
                now.append((t, ix[i].date(), lab))
            if not (252 <= i < n - H - 1 and ix[i].year >= 1999):
                continue
            e = o[i + 1]
            hh, ll, oo = h[i + 1:i + H + 1], l[i + 1:i + H + 1], o[i + 1:i + H + 1]
            up, dn = np.flatnonzero(hh >= e * (1 + TP)), np.flatnonzero(ll <= e * (1 + SL))
            if dn.size and (not up.size or dn[0] <= up[0]):
                b = min(SL, oo[dn[0]] / e - 1)
            elif up.size:
                b = max(TP, oo[up[0]] / e - 1)
            else:
                b = c[i + H] / e - 1
            rows.append((t, lab, ix[i], *(c[i + k] / e - 1 for k in (5, 10, 20)), c[i + 21] / e - 1, c[i + H] / e - 1, hh.max() / e - 1, b, vol63[i], *exits(o, h, l, i, H)))

r = pd.DataFrame(rows, columns=["t", "lab", "date", "r5", "r10", "r20", "r21", "r42", "mx", "br", "vol"] + cols())
r[["r5", "r10", "r20", "r21", "r42", "mx", "br"]] *= 100
hiv = r.vol >= r[r.lab == "random day"].vol.quantile(2 / 3)  # most volatile third of stock-days
pct = lambda m: m.mean() * 100
print(f"{'setup':<42}{'n':>6}{'/stk/yr':>8}{'21d%':>6}{'42d%':>6}{'med':>6}{'>=10%':>6}{'>=20%':>6}{'<=-10':>6}"
      f"{'hi+20':>6}{'brkt%':>6}{'bwin':>5}{'99-12':>7}{'13-26':>6}{'hiVol>=20':>10}")
for lab, x in r.groupby("lab", sort=False):
    v, late = x[hiv[x.index]], x.date.dt.year >= 2013
    print(f"{lab:<42}{len(x):>6}{len(x) / len(ST) / 26:>8.2f}{x.r21.mean():>6.1f}{x.r42.mean():>6.1f}{x.r42.median():>6.1f}"
          f"{pct(x.r42 >= 10):>6.0f}{pct(x.r42 >= 20):>6.0f}{pct(x.r42 <= -10):>6.0f}{pct(x.mx >= 20):>6.0f}"
          f"{x.br.mean():>6.1f}{pct(x.br > 0):>5.0f}{x[~late].br.mean():>7.1f}{x[late].br.mean():>6.1f}{pct(v.r42 >= 20):>10.0f}")

print("\nexits within 42d: best high median %, % hitting each target before a -20% low; all 68, then MSFT")
print(table(r, "lab").to_string())
print(table(r[r.t == "MSFT"], "lab").to_string())
print("\nfiring in the last 10 trading days")
for t, dt, lab in sorted(now, key=lambda z: z[1], reverse=True):
    print(f"  {dt}  {t:<6}{lab}")

print("\nMSFT: per setup, then each trade of the rarer setups")
m = r[r.t == "MSFT"]
print(m.groupby("lab", sort=False).agg(n=("r42", "size"), r42=("r42", "mean"), med=("r42", "median"),
      p10=("r42", lambda x: (x >= 10).mean() * 100), p20=("r42", lambda x: (x >= 20).mean() * 100),
      m10=("r42", lambda x: (x <= -10).mean() * 100), brkt=("br", "mean"), bwin=("br", lambda x: (x > 0).mean() * 100)).round(1).to_string())
print(m[(m.lab != "random day") & (m.groupby("lab").lab.transform("size") <= 40)]
      .assign(date=m.date.dt.date)[["lab", "date", "r21", "r42", "mx", "br"]].round(1).to_string(index=False))

print("\nby hold (trading days after the signal, from the next open): mean% / win% / share >= +10%")
for who, x in [("all 68", r), ("MSFT", r[r.t == "MSFT"])]:
    print(f"\n{who:<42}{'n':>6}" + "".join(f"{k + 'd':>20}" for k in ("5", "10", "20", "42")))
    for lab, g in x.groupby("lab", sort=False):
        print(f"{lab:<42}{len(g):>6}" + "".join(f"{g[k].mean():>8.1f}{(g[k] > 0).mean() * 100:>6.0f}{(g[k] >= 10).mean() * 100:>6.0f}"
                                              for k in ("r5", "r10", "r20", "r42")))
