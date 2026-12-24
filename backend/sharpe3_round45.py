"""Sharpe-3 round 45: credible buyback = share-count shrinker book (backend/buyback_book_perfect.py best cell: shares shrink < -2% + low vol half +
large third, equal weight), monthly, raw and minus SPY, added to the turbulence-gated four-signal portfolio + .5 earnings yield (monthly compounding).
Book scaled to 10% IS vol, weight picked on IS 2020-03..2022 from 0.1-1.0; Sharpe on monthly returns x sqrt(12). Backlog 33 (line 108)."""
import contextlib, io
src = open("buyback_book_perfect.py").read()
with contextlib.redirect_stdout(io.StringIO()):
    exec(src[:src.index("# sleeve on the live stack")])
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
sr = lambda x: x.mean() / x.std() * 252 ** .5
nb = lambda x: sr(x.drop(x.nlargest(10).index))
I, O = slice("2020-03-03", "2022"), slice("2023", None)
E = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "TLT", "GLD"]
px = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2018-01-01' and ticker in {tuple(E)}", connection)
R = px.pivot(index="date", columns="ticker", values="close").pipe(lambda c: c.set_axis(pd.to_datetime(c.index))).sort_index().pct_change(fill_method=None).dropna()
t = pd.Series({dd: (lambda x, h: float((x - h.mean()) @ np.linalg.pinv(h.cov()) @ (x - h.mean())))(R.iloc[i], R.iloc[i - 252:i]) for i, dd in enumerate(R.index) if i >= 252})
hot = (t > t.rolling(252, min_periods=126).quantile(.9)).shift(1).reindex(p4.index).fillna(False).astype(bool)
ey = pd.read_csv("_eq_factor.csv", index_col=0, parse_dates=True)["earnings yield"].reindex(p4.index).fillna(0)
z = ey * .1 / (ey[I].std() * 252 ** .5)
base = p4.where(~hot, p4 * .5) + .5 * z
M = lambda x: (1 + x).resample("ME").prod() - 1
ms = lambda x: x.mean() / x.std() * 12 ** .5
bm = M(base)[:-1]
spy = pd.read_sql("select date, close from core_candle where ticker = 'SPY' and date >= '2019-01-01' order by date", connection, index_col="date", parse_dates=["date"]).close
sm = spy.resample("ME").last().pct_change()
bk = series[best]
bk.index = bk.index.to_period("M").to_timestamp("M")
print(f"best cell {best}; reference monthly IS {ms(bm[I]):.2f} OOS {ms(bm[O]):.2f} without 3 best months {ms(bm[O].drop(bm[O].nlargest(3).index)):.2f}")
for nm, x in (("shrinker book", bk), ("shrinker book minus SPY", bk - sm.reindex(bk.index))):
    x = x.reindex(bm.index).fillna(0)
    x = x * .1 / (x[I].std() * 12 ** .5)
    ws = {w: ms((bm + w * x)[I]) for w in np.arange(.1, 1.01, .1)}
    w = max(ws, key=ws.get)
    for v in sorted({w, .3, .5}):
        b = bm + v * x
        print(f"{nm:24} alone IS {ms(x[I]):.2f} OOS {ms(x[O]):.2f} corr {x.corr(bm):.2f} | w {v:.1f}{' (IS pick)' if v == w else ''}: "
              f"IS {ms(b[I]):.2f} OOS {ms(b[O]):.2f} without 3 best months {ms(b[O].drop(b[O].nlargest(3).index)):.2f}")
