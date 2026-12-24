"""Sharpe-3 round 36: calendar gates on p4. Witching week = the week (Mon-Fri) holding the 3rd Friday of Mar/Jun/Sep/Dec. Mega-cap earnings
cluster = trading days with >= 2 of AAPL MSFT NVDA AMZN GOOGL META TSLA reporting in the trailing 5 trading days (core_earningsevent.report_date,
known in advance). Reports p4's Sharpe inside vs outside each window per half, then the round-33 half-gate on the window if it is worse in both."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import pandas as pd
from django.db import connection
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
sr = lambda x: x.mean() / x.std() * 252 ** .5
I, O = slice("2020-03-03", "2022"), slice("2023", None)
d = p4.index.to_series()
third_fri = d.dt.month.isin([3, 6, 9, 12]) & (d.dt.day.between(15, 21)) & (d.dt.weekday == 4)
wk = d.dt.to_period("W")
witch = wk.isin(wk[third_fri])
ev = pd.read_csv("_megacap_earn.csv", parse_dates=["report_date"])  # EODHD earnings calendar (core_earningsevent has no mega-cap rows)
n = ev.groupby("report_date").size().reindex(p4.index, fill_value=0)
cluster = n.rolling(5, min_periods=1).sum() >= 2
print(f"events {len(ev)} ({ev.report_date.min().date()}..{ev.report_date.max().date()})")
for name, m in (("witching week", witch), ("mega-cap earnings cluster", cluster)):
    print(f"{name:26} {m.mean():.0%} days | p4 inside IS {sr(p4[I][m[I]]):.2f} OOS {sr(p4[O][m[O]]):.2f} | outside IS {sr(p4[I][~m[I]]):.2f} OOS {sr(p4[O][~m[O]]):.2f}"
          f" | half-gate IS {sr(p4.where(~m, p4 * .5)[I]):.2f} OOS {sr(p4.where(~m, p4 * .5)[O]):.2f}")
# witching gate g in {0, .5}, alone and with round 33's turbulence half-gate and .5 EY; g picked on IS
import numpy as np
E = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "TLT", "GLD"]
px = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2018-01-01' and ticker in {tuple(E)}", connection)
R = px.pivot(index="date", columns="ticker", values="close").pipe(lambda c: c.set_axis(pd.to_datetime(c.index))).pct_change(fill_method=None).dropna()
t = pd.Series({d: (lambda x, h: float((x - h.mean()) @ np.linalg.pinv(h.cov()) @ (x - h.mean())))(R.iloc[i], R.iloc[i - 252:i]) for i, d in enumerate(R.index) if i >= 252})
hot = (t > t.rolling(252, min_periods=126).quantile(.9)).shift(1).reindex(p4.index).fillna(False).astype(bool)
ey = pd.read_csv("_eq_factor.csv", index_col=0, parse_dates=True)["earnings yield"].reindex(p4.index).fillna(0)
z = ey * .1 / (ey[I].std() * 252 ** .5)
nb = lambda x: sr(x.drop(x.nlargest(10).index))
print("witching by year inside p4:", {y: round(sr(g), 2) for y, g in p4[witch].groupby(p4[witch].index.year)})
for g in (0, .5):
    w = pd.Series(np.where(witch, g, np.where(hot, .5, 1)), p4.index)
    for name, x in ((f"witch {g}", p4.where(~witch, p4 * g)), (f"witch {g} + turb", p4 * w), (f"witch {g} + turb + .5 EY", p4 * w + .5 * z)):
        print(f"{name:24} IS {sr(x[I]):.2f} OOS {sr(x[O]):.2f} no-10-best {nb(x[O]):.2f}")
print("cluster by year inside p4:", {y: round(sr(g), 2) for y, g in p4[cluster].groupby(p4[cluster].index.year)})
for g in (0, .5):
    w = pd.Series(np.where(cluster, g, np.where(hot, .5, 1)), p4.index)
    for name, x in ((f"cluster {g}", p4.where(~cluster, p4 * g)), (f"cluster {g} + turb + .5 EY", p4 * w + .5 * z)):
        print(f"{name:27} IS {sr(x[I]):.2f} OOS {sr(x[O]):.2f} no-10-best {nb(x[O]):.2f}")
# p4 earns more inside clusters every year: size up u there (turbulence half-gate wins when both fire); u picked on IS
for u in (1.25, 1.5, 2):
    w = pd.Series(np.where(hot, .5, np.where(cluster, u, 1)), p4.index)
    for name, x in ((f"up {u} in clusters + turb", p4 * w), (f"up {u} in clusters + turb + .5 EY", p4 * w + .5 * z)):
        print(f"{name:34} IS {sr(x[I]):.2f} OOS {sr(x[O]):.2f} no-10-best {nb(x[O]):.2f} by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
