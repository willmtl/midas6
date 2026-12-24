"""Sharpe-3 round 21: faster stock anomalies on the same PIT data as sharpe3_factors.py.
Universe = top 1000 by 60d median dollar volume, price > $5, each day. Quintile long/short, equal weight, 10 bp per side on turnover.
Short-term reversal: rank of -5d return, rebalanced weekly. Post-earnings drift: SUE = (net income - 4q ago) / 8q std of that change,
live for 60 trading days after the filing's avail_date. Writes _eq_factor2.csv for sharpe3.py."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection

q = lambda s: pd.read_sql(s, connection)
px = q("select ticker, date, close, volume from core_candle where date >= '2018-12-01'")
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C.notna().sum(1) > 500]  # trading days only: crypto weekend rows put month-end snapshots on 1-ticker days and zero Monday returns
DV = (C * px.pivot(index="date", columns="ticker", values="volume").reindex(C.index)).rolling(60, min_periods=40).median()
R = C.pct_change(fill_method=None).clip(-.5, .5)
U = DV.where(C > 5).rank(axis=1, ascending=False) <= 1000

fr = q("select ticker, avail_date, period_end, net_income from core_financialreport where avail_date >= '2016-01-01' and net_income is not null")
from pit_fundamentals import repaired_avail_dates  # lag < 10d rows are restatements: same floor as every PIT study (45/90/120d by filing frequency)
fr["avail_date"] = pd.concat([repaired_avail_dates(x.period_end, x.avail_date) for _, x in fr.groupby("ticker")])
fr["net_income"] = fr["net_income"].astype(float)
fr = fr.sort_values(["ticker", "period_end"])
d4 = fr["net_income"] - fr.groupby("ticker")["net_income"].shift(4)
fr["sue"] = d4 / d4.groupby(fr["ticker"]).transform(lambda s: s.rolling(8, min_periods=4).std())
fr = fr.replace([np.inf, -np.inf], np.nan).dropna(subset=["sue"])
fr["d"] = C.index[np.minimum(C.index.searchsorted(fr["avail_date"], side="right"), len(C.index) - 1)]  # first session after filing
SUE = fr.groupby(["d", "ticker"])["sue"].last().unstack().reindex(index=C.index, columns=C.columns).ffill(limit=60)

def ls(sig):
    rk = sig.where(U).rank(axis=1, pct=True)
    L, S = (rk >= .8).astype(float), (rk <= .2).astype(float)
    return L.div(L.sum(1), axis=0).fillna(0) - S.div(S.sum(1), axis=0).fillna(0)

rev = ls(-(C / C.shift(5) - 1))
rev = rev.where(pd.Series(np.arange(len(rev)) % 5 == 0, index=rev.index), np.nan).ffill()  # weekly rebalance
out = {}
for k, Wt in (("reversal 5d weekly", rev), ("earnings drift SUE", ls(SUE))):
    Wt = Wt.shift().fillna(0).loc["2020-02-01":]
    out[k] = (Wt * R.reindex(Wt.index).fillna(0)).sum(1) - Wt.diff().abs().sum(1) * .001
out = pd.DataFrame(out)
_tmp = str("_eq_factor2.csv") + ".tmp"
out.to_csv(_tmp)
os.replace(_tmp, "_eq_factor2.csv")
sr = lambda x: x.mean() / x.std() * 252 ** .5
for k in out:
    x = out[k]["2020-03-03":]
    print(f"{k:20} S all {sr(x):.2f} IS {sr(x[:'2022']):.2f} OOS {sr(x['2023':]):.2f} by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
