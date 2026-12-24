"""Sharpe-3 round 20: point-in-time equity factor long/short (SEC EDGAR FinancialReport, avail_date = real filing date; DB candles incl. delisted).
Monthly rebalance, universe = top 1000 by 60d median dollar volume with price > $5. Long top quintile, short bottom quintile, equal weight,
10 bp per side on turnover. Factors: earnings yield (TTM net income / mcap), gross profitability (TTM GP / assets), 12-1 momentum, composite.
Writes daily returns to _eq_factor.csv for the p4 blend in sharpe3.py."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
import price_basis

q = lambda s: pd.read_sql(s, connection)
px = q("select ticker, date, close, volume from core_candle where date >= '2018-12-01'")
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C.notna().sum(1) > 500]  # trading days only: crypto weekend rows put month-end snapshots on 1-ticker days and zero Monday returns
DV = (C * px.pivot(index="date", columns="ticker", values="volume").reindex(C.index)).rolling(60, min_periods=40).median()
R = C.pct_change(fill_method=None).clip(-.5, .5)
fr = q("select ticker, avail_date, period_end, net_income, gross_profit, total_assets, shares_outstanding from core_financialreport where avail_date >= '2018-01-01'")
from pit_fundamentals import repaired_avail_dates  # lag < 10d rows are restatements: same floor as every PIT study (45/90/120d by filing frequency)
fr["avail_date"] = pd.concat([repaired_avail_dates(x.period_end, x.avail_date) for _, x in fr.groupby("ticker")])
fr = fr.sort_values(["ticker", "period_end"])
g = fr.groupby("ticker")
fr["ni4"] = g["net_income"].transform(lambda s: s.rolling(4, min_periods=4).sum())
fr["gp4"] = g["gross_profit"].transform(lambda s: s.rolling(4, min_periods=4).sum())
fr = fr.sort_values(["avail_date", "period_end"])   # ties: the later period is the latest filing

SPL = price_basis.load_splits()
rebal = C.loc["2020-01-31":].resample("ME").last().index
rebal = [C.index[C.index <= d][-1] for d in rebal]
W = {k: [] for k in ("earnings yield", "gross profitability", "momentum 12-1", "composite")}
for d in rebal:
    p = C.loc[d]
    uni = DV.loc[d][(p > 5)].dropna().nlargest(1000).index
    f = fr[fr["avail_date"] < d].groupby("ticker").tail(1).set_index("ticker").reindex(uni)  # latest filing already public (whole row: .last() mixed filings per column)
    p_at = price_basis.as_traded_close(p[uni].to_frame(d).T, SPL).iloc[0]   # split-as-known-at-d price: candles are back-adjusted for later splits
    mcap = p_at * f["shares_outstanding"]
    i = C.index.get_loc(d)
    sig = pd.DataFrame({"earnings yield": f["ni4"] / mcap, "gross profitability": f["gp4"] / f["total_assets"],
                        "momentum 12-1": C.iloc[i - 21] / C.iloc[i - 252] - 1 if i >= 252 else np.nan}, index=uni)
    sig = sig.replace([np.inf, -np.inf], np.nan)
    sig["composite"] = sig.rank(pct=True).mean(1, skipna=False)
    for k in W:
        s = sig[k].dropna()
        lo, hi = s.quantile(.2), s.quantile(.8)
        w_ = pd.Series(0., index=s.index)
        w_[s >= hi] = 1 / (s >= hi).sum(); w_[s <= lo] = -1 / (s <= lo).sum()
        W[k].append(w_.rename(d))
out = {}
for k, ws in W.items():
    Wt = pd.concat(ws, axis=1).T.fillna(0).reindex(C.index).ffill().shift().fillna(0).loc["2020-02-01":]
    turn = Wt.diff().abs().sum(1)
    out[k] = (Wt * R.reindex(Wt.index)[Wt.columns].fillna(0)).sum(1) - turn * .001
out = pd.DataFrame(out)
_tmp = str("_eq_factor.csv") + ".tmp"
out.to_csv(_tmp)
os.replace(_tmp, "_eq_factor.csv")
sr = lambda x: x.mean() / x.std() * 252 ** .5
for k in out:
    x = out[k]["2020-03-03":]
    print(f"{k:20} S all {sr(x):.2f} IS {sr(x[:'2022']):.2f} OOS {sr(x['2023':]):.2f} by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
