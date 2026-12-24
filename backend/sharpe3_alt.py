"""Sharpe-3 round 24: cheap new streams. Data from sharpe3_alt_fetch.py (_alt/) and sharpe3_intraday_fetch.py (_intraday/SPY.parquet).
- insider buys: open-market purchases (Form 4 code P) >= $25k; any buyer, and clusters (>= 2 insiders of the same firm within 30 days). Long the
  names for 60 sessions from the close after the filing date, minus the equal-weight universe (top 1000 by dollar volume, price > $5).
- sentiment: EODHD daily news sentiment (count-weighted 'normalized'), top-500 names, quintile long/short; 5-day level weekly and 1-day daily.
- pre-FOMC drift (Lucca-Moench): long SPY from the prior close to 14:00 on scheduled FOMC days, 1 bp per side.
Signals dated d trade at the close of d+1; 10 bp per side on stock turnover. Writes _eq_alt.csv for sharpe3.py."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection

px = pd.read_sql("select ticker, date, close, volume from core_candle where date >= '2019-09-01'", connection)
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C.notna().sum(1) > 500]  # trading days only: crypto weekend rows put month-end snapshots on 1-ticker days and zero Monday returns
R = C.pct_change(fill_method=None).clip(-.9, 3)
DV = (C * px.pivot(index="date", columns="ticker", values="volume").reindex(C.index)).rolling(60, min_periods=40).median()
U = (DV.rank(axis=1, ascending=False) <= 1000) & (C > 5)
book = lambda W: (W.shift(1) * R).sum(1) - W.fillna(0).diff().abs().sum(1) * .001
first_session = lambda d: C.index[np.minimum(C.index.searchsorted(pd.to_datetime(d)), len(C.index) - 1)]
out = {}
sr = lambda x: x.mean() / x.std() * 252 ** .5

ib = pd.read_parquet("engine/.cache/backend/alt/insider.parquet")
ib = ib[ib.transactionAmount * ib.transactionPrice >= 25000].assign(rd=lambda x: pd.to_datetime(x.reportDate)).sort_values("rd")
ib["n"] = [ib[(ib.code == c) & ib.rd.between(d - pd.Timedelta(days=30), d)].ownerCik.nunique() for c, d in zip(ib.code, ib.rd)]
for lab, ev in (("insider any buy", ib), ("insider cluster", ib[ib.n >= 2])):
    E = pd.DataFrame(0., index=C.index, columns=C.columns)
    for c, d in zip(ev.code, ev.rd.map(first_session)):
        if c in E:
            E.at[d, c] = 1
    L = (E.shift(1).rolling(60, min_periods=1).max() > 0) & U
    W = L.div(L.sum(1), axis=0).fillna(0)
    out[lab] = book(W - U.div(U.sum(1), axis=0).mul(L.any(axis=1), axis=0))
    g = lambda W: (W.shift(1) * R).sum(1)["2020-03-03":]
    print(lab, "events", int(E.values.sum()), "avg names held", round(L.sum(1)["2020":].mean(), 1), "| gross ann. long", round(g(W).mean() * 252, 3),
          "universe", round(g(U.div(U.sum(1), axis=0)).mean() * 252, 3), "spread S", round(sr(g(W) - g(U.div(U.sum(1), axis=0))), 2), flush=True)

s = pd.read_parquet("engine/.cache/backend/alt/sentiment.parquet").assign(date=lambda x: pd.to_datetime(x.date))
s["w"] = s["normalized"] * s["count"]
P = lambda col: s.pivot_table(index="date", columns="ticker", values=col, aggfunc="sum").reindex(C.index).fillna(0)
num, cnt = P("w"), P("count")
for lab, n, freq in (("sentiment 5d weekly", 5, "W-FRI"), ("sentiment 1d daily", 1, None)):
    sig = (num.rolling(n).sum() / cnt.rolling(n).sum()).where(cnt.rolling(n).sum() >= 1).shift(1).where(U)
    rk = sig.rank(axis=1, pct=True)
    W = (rk >= .8).astype(float).div((rk >= .8).sum(1), axis=0) - (rk <= .2).astype(float).div((rk <= .2).sum(1), axis=0)
    if freq:
        W = W[W.index.isin(pd.Series(W.index, index=W.index).resample(freq).last())].reindex(W.index).ffill()
    print(lab, "gross S IS", round(sr((W.shift(1) * R).sum(1)["2020-03-03":"2022"]), 2), "OOS", round(sr((W.shift(1) * R).sum(1)["2023":]), 2), flush=True)
    out[lab] = book(W.fillna(0))

e = pd.read_parquet("engine/.cache/backend/alt/earnings.parquet").dropna(subset=["percent", "report_date"])
e = e[e.code.str[:-3].isin(C.columns)].assign(t=lambda x: x.code.str[:-3])
i = C.index.searchsorted(pd.to_datetime(e.report_date)) + (e.before_after_market != "BeforeMarket")  # first close after the news (unknown timing = next day)
e = e[i < len(C.index)].assign(d=C.index[i[i < len(C.index)]])
X = e.groupby(["d", "t"]).percent.last().unstack().reindex(index=C.index, columns=C.columns).ffill(limit=60).where(U)
rk = X.rank(axis=1, pct=True)
W = (rk >= .8).astype(float).div((rk >= .8).sum(1), axis=0).fillna(0) - (rk <= .2).astype(float).div((rk <= .2).sum(1), axis=0).fillna(0)
out["analyst surprise drift"] = book(W)
print("analyst surprise drift events", len(e), "gross S IS", round(sr((W.shift(1) * R).sum(1)["2020-03-03":"2022"]), 2), "OOS", round(sr((W.shift(1) * R).sum(1)["2023":]), 2), flush=True)

FOMC = """2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16 2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22
2021-11-03 2021-12-15 2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14
2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19
2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09""".split()
b = pd.read_parquet("engine/.cache/backend/intraday/SPY.parquet").reset_index()
b["d"] = b.t.dt.normalize()
p = pd.DataFrame({"close": b.groupby("d").close.last(), "p1400": b[b.t.dt.strftime("%H:%M") == "13:59"].set_index("d").close})
out["pre-FOMC SPY"] = (p.p1400 / p.close.shift() - 1 - .0002)[pd.to_datetime(FOMC)].reindex(C.index).fillna(0)

out = pd.DataFrame(out)["2020":]
out.to_csv("_eq_alt.csv")
sr = lambda x: x.mean() / x.std() * 252 ** .5
for k in out:
    x = out[k]["2020-03-03":]
    print(f"{k:22} S IS {sr(x[:'2022']):5.2f} OOS {sr(x['2023':]):5.2f} by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
