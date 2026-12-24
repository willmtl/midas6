"""Sharpe-3 round 38: Nasdaq-100 reconstitution window and mega-cap buyback-blackout share as gates on turbulence-gated p4 + .5 EY.
Reconstitution window = trading days from the Monday after the 2nd Friday of December through the 3rd Friday (announcement to effective),
plus the July 2023 special rebalance (2023-07-10..2023-07-21). Blackout: each of AAPL MSFT NVDA AMZN GOOGL META TSLA is assumed blacked out
from the 15th of the quarter's last month until 2 trading days after its report date; share = blacked-out names / 7 (all known in advance)."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
sr = lambda x: x.mean() / x.std() * 252 ** .5
nb = lambda x: sr(x.drop(x.nlargest(10).index))
I, O = slice("2020-03-03", "2022"), slice("2023", None)
d = p4.index.to_series()
# turbulence gate, as round 33
E = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "TLT", "GLD"]
px = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2018-01-01' and ticker in {tuple(E)}", connection)
R = px.pivot(index="date", columns="ticker", values="close").pipe(lambda c: c.set_axis(pd.to_datetime(c.index))).sort_index().pct_change(fill_method=None).dropna()
t = pd.Series({dd: (lambda x, h: float((x - h.mean()) @ np.linalg.pinv(h.cov()) @ (x - h.mean())))(R.iloc[i], R.iloc[i - 252:i]) for i, dd in enumerate(R.index) if i >= 252})
hot = (t > t.rolling(252, min_periods=126).quantile(.9)).shift(1).reindex(p4.index).fillna(False).astype(bool)
ey = pd.read_csv("_eq_factor.csv", index_col=0, parse_dates=True)["earnings yield"].reindex(p4.index).fillna(0)
z = ey * .1 / (ey[I].std() * 252 ** .5)

dec = d.dt.month == 12
recon = dec & (d >= d.where(dec).groupby(d.dt.year).transform(lambda s: s[(s.dt.weekday == 4) & s.dt.day.between(8, 14)].min() + pd.Timedelta(days=3))) \
            & (d <= d.where(dec).groupby(d.dt.year).transform(lambda s: s[(s.dt.weekday == 4) & s.dt.day.between(15, 21)].min()))
recon |= d.between("2023-07-10", "2023-07-21")
ev = pd.read_csv("_megacap_earn.csv", parse_dates=["report_date"])
pos = {dd: i for i, dd in enumerate(p4.index)}
black = pd.DataFrame(0, p4.index, sorted(ev.ticker.unique()))
for tk, rd in ev.itertuples(index=False):
    qm = (rd - pd.offsets.QuarterEnd(1)) if rd.month not in (3, 6, 9, 12) or rd.day > 20 else rd
    start = pd.Timestamp(qm.year, qm.month, 15)
    i = p4.index.searchsorted(rd)
    end = p4.index[min(i + 2, len(p4) - 1)]
    black.loc[start:end, tk] = 1
share = black.mean(axis=1)
print(f"recon days IS {recon[I].sum()} OOS {recon[O].sum()}; blackout share mean {share.mean():.2f}")
for name, m in (("reconstitution window", recon), ("blackout share >= 5/7", share >= 5 / 7), ("blackout share <= 2/7", share <= 2 / 7)):
    print(f"{name:24} p4 inside IS {sr(p4[I][m[I]]):.2f} OOS {sr(p4[O][m[O]]):.2f} | outside IS {sr(p4[I][~m[I]]):.2f} OOS {sr(p4[O][~m[O]]):.2f}")
for lo, hi in ((0, 2 / 7), (2 / 7, 5 / 7), (5 / 7, 1.01)):
    m = (share >= lo) & (share < hi)
    print(f"share [{lo:.2f},{hi:.2f}) days IS {m[I].sum()} OOS {m[O].sum()}: p4 IS {sr(p4[I][m[I]]):.2f} OOS {sr(p4[O][m[O]]):.2f}")
g = p4.where(~hot, p4 * .5)
rows = [("turbulence (reference)", pd.Series(1.0, p4.index))]
for w in (.5, 1.5):
    rows += [(f"recon x{w}", recon.map({True: w, False: 1.0})), (f"blackout>=5/7 x{w}", (share >= 5 / 7).map({True: w, False: 1.0}))]
rows += [("size 1.25 - .5*share", 1.25 - .5 * share), ("size .75 + .5*share", .75 + .5 * share)]
for name, w in rows:
    b = g * w + .5 * z
    print(f"{name:24} + turb + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
