#!/usr/bin/env python3
"""Revenue-baseline study (user: "if it traded at $1 per $1B of revenue it should trade at $2 per $2B; below that = opportunity").
Per SHARE, so dilution counts: baseline = the company's OWN trailing median P/S (as-traded price / TTM revenue per share,
past 36 months, PIT by FinancialReport.avail_date). fair price = baseline P/S x current revenue/share.
disc = price/fair - 1 (negative = cheap vs its own history). Monthly, every name with revenue history (incl. delisted).
Outputs forward 6m/12m return minus SPY by disc bucket, split by TTM revenue growing vs shrinking (the user's case is
"revenue grew, price didn't"), plus a monthly cheapest-quintile portfolio vs SPY.
Run: deck-stack exec backend -- python -u ps_baseline_study.py"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from collections import defaultdict
import price_basis
from core.models import Candle, Sector, FinancialReport

START, BASE_M, MIN_BASE_M = "2010-01-01", 36, 24
MIN_MCAP, MIN_PRICE = 5e8, 5.0
BINS = [-np.inf, -0.5, -0.3, -0.15, 0, 0.15, 0.3, np.inf]
LABELS = ["<-50%", "-50..-30", "-30..-15", "-15..0", "0..+15", "+15..+30", ">+30%"]

etfs = set(Sector.objects.values_list("etf", flat=True)) | {"SPY", "QQQ"}
frs = defaultdict(list)
for tk, pe, ad, rev, sh in (FinancialReport.objects.exclude(revenue=None).filter(shares_outstanding__gt=0)
                            .values_list("ticker", "period_end", "avail_date", "revenue", "shares_outstanding")):
    if tk not in etfs and pe:
        frs[tk].append((pd.Timestamp(pe), ad, float(rev), float(sh)))
from pit_fundamentals import repaired_avail_dates   # raw avail_date can be <= period_end (look-ahead)
for tk, rows in frs.items():
    frs[tk] = [(r[0], pd.Timestamp(a), r[2], r[3]) for a, r in zip(repaired_avail_dates([r[0] for r in rows], [r[1] for r in rows]), rows)]
print(f"names with revenue+shares {len(frs)}", flush=True)

spy = pd.DataFrame(list(Candle.objects.filter(ticker="SPY", interval="1d", date__gte=START).values_list("date", "close")),
                   columns=["date", "close"])
spy["date"] = pd.to_datetime(spy["date"])
spy_m = spy.set_index("date")["close"].astype(float).resample("ME").last()
if spy["date"].max() < spy["date"].max() + pd.offsets.BMonthEnd(0):   # data ends mid-month: drop the partial last month
    spy_m = spy_m.iloc[:-1]
midx = spy_m.index

tickers = sorted(frs)
close_m = {}
for i in range(0, len(tickers), 200):
    q = Candle.objects.filter(ticker__in=tickers[i:i + 200], interval="1d", date__gte=START).values_list("ticker", "date", "close")
    df = pd.DataFrame(list(q), columns=["ticker", "date", "close"])
    if df.empty:
        continue
    df["date"] = pd.to_datetime(df["date"]); df["close"] = df["close"].astype(float)
    for tk, g in df.groupby("ticker", sort=False):
        s = g.sort_values("date").set_index("date")["close"].resample("ME").last().reindex(midx)
        # delisted names: drop the stale tail after the last real bar so fwd returns don't run past delisting
        close_m[tk] = s.where(s.index <= g["date"].max() + pd.offsets.MonthEnd(0))
close_m = pd.DataFrame(close_m)
traded_m = price_basis.as_traded_close(close_m)
print(f"names with monthly closes {close_m.shape[1]}", flush=True)

# PIT TTM revenue/share and yoy TTM growth, stepped in at each quarter's avail_date
rps_m, gr_m = {}, {}
for tk in close_m.columns:
    q = pd.DataFrame(sorted(frs[tk]), columns=["pe", "ad", "rev", "sh"]).drop_duplicates("pe", keep="last")
    q["ttm"] = q["rev"].rolling(4).sum()
    # 4 rows must span ~one year, else a missing quarter makes a fake TTM
    q.loc[(q["pe"] - q["pe"].shift(3)).dt.days > 300, "ttm"] = np.nan
    q["growth"] = q["ttm"] / q["ttm"].shift(4) - 1
    q = q.dropna(subset=["ttm"])
    q = q[q["ttm"] > 0]
    if q.empty:
        continue
    q = q.sort_values("ad").groupby(q["ad"] + pd.offsets.MonthEnd(0)).last()
    rps_m[tk] = (q["ttm"] / q["sh"]).reindex(midx, method="ffill", limit=6)  # stale >6m after last filing = unknown
    gr_m[tk] = q["growth"].reindex(midx, method="ffill", limit=6)
rps_m, gr_m = pd.DataFrame(rps_m), pd.DataFrame(gr_m)
cols = rps_m.columns
ps = traded_m[cols] / rps_m
base = ps.shift(1).rolling(BASE_M, min_periods=MIN_BASE_M).median()
disc = ps / base - 1
shares_m = {}
for tk in cols:
    q = sorted((ad, sh) for _, ad, _, sh in frs[tk])
    shares_m[tk] = pd.Series([s for _, s in q], index=[a + pd.offsets.MonthEnd(0) for a, _ in q]).groupby(level=0).last().reindex(midx, method="ffill")
mcap = traded_m[cols] * pd.DataFrame(shares_m)
ok = (mcap >= MIN_MCAP) & (traded_m[cols] >= MIN_PRICE) & disc.notna()

rows = []
for h in (6, 12):
    fwd = close_m[cols].ffill().shift(-h) / close_m[cols] - 1   # delisted inside the horizon: exit at the last price, not dropped as NaN
    spy_fwd = spy_m.shift(-h) / spy_m - 1
    ex = fwd.sub(spy_fwd, axis=0)
    m = ok & ex.notna()
    long = pd.DataFrame({"disc": disc[m].stack(), "ex": ex[m].stack(), "growth": gr_m[cols][m].stack().reindex(disc[m].stack().index)})
    long["bucket"] = pd.cut(long["disc"], BINS, labels=LABELS)
    long["rev"] = np.where(long["growth"] > 0, "rev up", np.where(long["growth"] <= 0, "rev down", "rev ?"))
    for (b, r), g in long.groupby(["bucket", "rev"], observed=True):
        rows.append({"h": f"{h}m", "bucket": b, "rev": r, "n": len(g), "mean_ex": g["ex"].mean(),
                     "median_ex": g["ex"].median(), "beat_spy": (g["ex"] > 0).mean()})
    for b, g in long.groupby("bucket", observed=True):
        rows.append({"h": f"{h}m", "bucket": b, "rev": "all", "n": len(g), "mean_ex": g["ex"].mean(),
                     "median_ex": g["ex"].median(), "beat_spy": (g["ex"] > 0).mean()})
res = pd.DataFrame(rows).sort_values(["h", "rev", "bucket"])
pd.set_option("display.width", 200)
print(res.to_string(index=False, float_format=lambda x: f"{x:+.3f}"))

# Monthly portfolio: equal-weight cheapest quintile (with revenue up), held 1 month, vs SPY
r1 = close_m[cols].ffill().shift(-1) / close_m[cols] - 1   # delisted names exit at the last price
spy1 = spy_m.shift(-1) / spy_m - 1
port = {}
for d in midx[:-1]:
    x = disc.loc[d][ok.loc[d] & (gr_m[cols].loc[d] > 0) & r1.loc[d].notna()]
    if len(x) >= 25:
        port[d] = r1.loc[d][x[x <= x.quantile(0.2)].index].mean()
port = pd.Series(port)
yr = pd.DataFrame({"cheap_q1": port, "spy": spy1.reindex(port.index)})
yearly = (1 + yr).groupby(yr.index.year).prod() - 1
print("\ncheapest-quintile (rev up) vs SPY, by year:")
print(yearly.to_string(float_format=lambda x: f"{x:+.1%}"))
n_y = len(yr) / 12
print(f"CAGR cheap_q1 {((1 + yr['cheap_q1']).prod()) ** (1 / n_y) - 1:+.1%}  SPY {((1 + yr['spy']).prod()) ** (1 / n_y) - 1:+.1%}  months {len(yr)}")
