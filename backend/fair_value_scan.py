#!/usr/bin/env python3
"""TODAY'S FAIR-PRICE SCANNER (user: "implement a scanner with our data" for a company's fair price).
Per name, per method: baseline = the company's OWN trailing median multiple (past 60 months, split-adjusted price, PIT by
avail_date), fair price = baseline x current TTM fundamental per share. Methods: P/S, P/E, P/FCF, P/B (a method is
skipped when its fundamental is <= 0). fair = median of the methods; upside = fair/price - 1; z = mean over methods of
the current log-multiple's z-score vs its own history.
Growth-adjusted (cs_fair): past multiples priced past growth expectations, so also fit TODAY's market price of growth
across the universe, log P/S ~ TTM revenue growth + FCF margin + sector; cs_fair = fitted P/S x revenue/share. Universe: top 500 US by market cap (as value_screen_now.py).
Run: deck-stack exec backend -- python -u fair_value_scan.py"""
import os, json, datetime as dt
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from core.models import Candle, FinancialReport, Fundamental, Sector
from pit_fundamentals import repaired_avail_dates

BASE_M, MIN_BASE_M, TOP_N = 60, 24, 500
FIELDS = dict(ps="revenue", pe="net_income", pfcf="free_cash_flow")  # TTM sums; P/B uses latest equity
today = pd.Timestamp.now("America/New_York").date()   # container clock is UTC
start = pd.Timestamp(today) - pd.DateOffset(months=BASE_M + 2)

etfs = set(Sector.objects.values_list("etf", flat=True)) | {"SPY", "QQQ"}
fr = pd.DataFrame(list(FinancialReport.objects.filter(avail_date__lte=today, shares_outstanding__gt=0).values(
    "ticker", "period_end", "avail_date", "shares_outstanding", "total_equity", *FIELDS.values())))
fr = fr[~fr.ticker.str.contains(".", regex=False) & ~fr.ticker.isin(etfs)]  # US only: foreign mcaps are in local currency
fr["period_end"], fr["avail_date"] = pd.to_datetime(fr.period_end), pd.to_datetime(fr.avail_date)
fr = fr.sort_values(["ticker", "period_end"]).drop_duplicates(["ticker", "period_end"], keep="last")
fr["avail_date"] = fr.groupby("ticker", group_keys=False).apply(lambda g: repaired_avail_dates(g.period_end, g.avail_date))   # raw avail can predate period_end (look-ahead)
fr = fr[fr.avail_date <= pd.Timestamp(today)]

# universe: top 500 by mcap on the latest close; drop ADRs whose reports are in local currency (EODHD P/B check)
last = fr.groupby("ticker").last()
lc = pd.DataFrame(list(Candle.objects.filter(interval="1d", ticker__in=list(last.index), date__gte=today - dt.timedelta(days=10))
                       .order_by("date").values_list("ticker", "date", "close")), columns=["ticker", "date", "close"])
lc = lc[lc.date >= lc.date.max() - dt.timedelta(days=7)].groupby("ticker").last()
fpb = dict(Fundamental.objects.filter(pb_ratio__gt=0).order_by("ticker", "date").values_list("ticker", "pb_ratio"))
u = last.join(lc, how="inner")
u["mcap"] = u.close.astype(float) * u.shares_outstanding
pb_now = u.mcap / u.total_equity.where(u.total_equity > 0)
bad = [t for t in u.index if t in fpb and pd.notna(pb_now[t]) and not 1 / 3 < pb_now[t] / fpb[t] < 3]
u = u.drop(bad).nlargest(TOP_N, "mcap")
tickers = list(u.index)
print(f"universe {len(tickers)}  newest bar {lc.date.max()}  dropped currency-mismatch {len(bad)}", flush=True)

close = {}
for i in range(0, len(tickers), 200):
    df = pd.DataFrame(list(Candle.objects.filter(ticker__in=tickers[i:i + 200], interval="1d", date__gte=start)
                           .values_list("ticker", "date", "close")), columns=["ticker", "date", "close"])
    df["date"], df["close"] = pd.to_datetime(df.date), df.close.astype(float)
    for tk, g in df.groupby("ticker", sort=False):
        close[tk] = g.set_index("date")["close"].sort_index().resample("ME").last()
close_m = pd.DataFrame(close)
midx = close_m.index

rows, jumps = [], 0
for tk, q in fr[fr.ticker.isin(close_m.columns)].groupby("ticker"):
    q = q.set_index("period_end")
    # shares are as-reported (candles are split-adjusted); a ~1.5x+ quarter jump (3:2 included) = a split or big M&A: per-share history breaks
    sh = q.shares_outstanding[q.avail_date >= start].astype(float)
    if ((sh / sh.shift()).dropna().pipe(lambda j: (j >= 1.45) | (j <= 1 / 1.45))).any():
        jumps += 1
        continue
    per_share = {}
    for k, f in FIELDS.items():
        ttm = q[f].astype(float).rolling(4).sum()
        # 4 rows must span ~one year, else a missing quarter makes a fake TTM
        per_share[k] = ttm.where((q.index.to_series() - q.index.to_series().shift(3)).dt.days <= 300) / q.shares_outstanding
    per_share["pb"] = q.total_equity.astype(float) / q.shares_outstanding
    ps_q = pd.DataFrame(per_share).set_index(q.avail_date + pd.offsets.MonthEnd(0))
    ps_m = ps_q.groupby(level=0).last().reindex(midx, method="ffill")
    px_hist, px = close_m[tk], float(u.close[tk])
    r = dict(ticker=tk, px=px, mcap_b=u.mcap[tk] / 1e9)
    fairs, zs = [], []
    for k in ps_m.columns:
        fund = ps_m[k].where(ps_m[k] > 0)
        mult = (px_hist / fund).iloc[:-1].dropna()  # history only: the current month is what we judge
        cur = ps_m[k].iloc[-1]
        # >=80% of the window with a positive fundamental: a loss-making / negative-equity past gives no baseline (ALNY)
        if len(mult) < MIN_BASE_M or not cur > 0 or (ps_m[k].iloc[-BASE_M - 1:-1] > 0).mean() < 0.8:
            continue
        lm = np.log(mult.iloc[-BASE_M:])
        fair = float(np.exp(lm.median()) * cur)
        r[f"{k}_fair"] = fair
        fairs.append(fair)
        if lm.std() > 0:
            zs.append((np.log(px / cur) - lm.mean()) / lm.std())
    if not fairs:
        continue
    rev = q.revenue.astype(float).iloc[-8:]
    r.update(fair=float(np.median(fairs)), n=len(fairs), z=np.mean(zs) if zs else np.nan,
             rev_g=100 * (rev.iloc[-4:].sum() / rev.iloc[:4].sum() - 1) if len(rev) == 8 and rev.iloc[:4].sum() > 0 else np.nan)
    r["upside"] = 100 * (r["fair"] / px - 1)
    r.update(rps=ps_m.ps.iloc[-1], fcf_m=100 * ps_m.pfcf.iloc[-1] / ps_m.ps.iloc[-1])
    rows.append(r)

df = pd.DataFrame(rows)
print(f"priced {len(df)}  skipped share-count jump {jumps}  median upside {df.upside.median():+.1f}%  median z {df.z.median():+.2f}")
# sector from the yfinance snapshot (missing -> "other")
snap = json.load(open("/app/.data/fundamentals/all_fundamentals.json"))["tickers"]
df["sector"] = df.ticker.map(lambda t: (snap.get(t) or {}).get("sector") or "other")
# clipped: a few hyper-growth / deep-loss names would swamp the OLS
X = pd.DataFrame(dict(g=df.rev_g.clip(-50, 100), m=df.fcf_m.clip(-50, 60)))
fit = (df.rps > 0) & X.notna().all(axis=1)
A = np.column_stack([np.ones(len(df)), X.fillna(0), pd.get_dummies(df.sector, drop_first=True, dtype=float)])
y = np.log(df.px / df.rps.where(df.rps > 0))
for _ in range(2):
    beta = np.linalg.lstsq(A[fit], y[fit], rcond=None)[0]
    # P/S >7x off the fit = data, not price: ADRs reporting in local currency (CNY, INR, TWD...) or broken revenue
    bad = fit & ((y - A @ beta).abs() > 2)
    fit &= ~bad
r2 = 1 - ((y[fit] - A[fit] @ beta) ** 2).sum() / ((y[fit] - y[fit].mean()) ** 2).sum()
df.loc[fit, "cs_fair"] = np.exp(A[fit] @ beta) * df.rps[fit]
df["cs_up"] = 100 * (df.cs_fair / df.px - 1)
df["both"] = df[["upside", "cs_up"]].min(axis=1, skipna=False)
print(f"sector known {(df.sector != 'other').sum()}  P/S >7x off fit (no cs_fair): {' '.join(df.ticker[(df.rps > 0) & X.notna().all(axis=1) & ~fit])}")
print(f"market price of growth: log P/S = {beta[0]:.2f} + {beta[1]:.4f} x rev_g% + {beta[2]:.4f} x fcf_margin% + sector  R2 {r2:.2f}  n {fit.sum()}")
pd.set_option("display.width", 220)
cols = ["ticker", "px", "fair", "upside", "z", "n", "ps_fair", "pe_fair", "pfcf_fair", "pb_fair", "cs_fair", "cs_up", "rev_g", "fcf_m", "mcap_b"]
fmt = {c: "{:.2f}".format for c in cols[1:]} | dict(upside="{:+.0f}%".format, z="{:+.2f}".format, n="{:.0f}".format,
                                                    cs_up="{:+.0f}%".format, rev_g="{:+.0f}%".format, fcf_m="{:.0f}%".format, mcap_b="{:.0f}".format)
# >=3 methods agree and TTM revenue still growing: cheap vs own history without a shrinking business (value trap)
cheap = df[(df.n >= 3) & (df.rev_g > 0)].nlargest(30, "upside")
print(f"\n== cheapest vs own history (>=3 methods, TTM revenue growing): top 30")
print(cheap[cols].to_string(index=False, formatters=fmt, na_rep="-"))
print(f"\n== cheap on BOTH own history and today's price of growth (>=3 methods, revenue growing): ranked by the smaller upside")
print(df[(df.n >= 3) & (df.rev_g > 0) & (df.both > 0)].nlargest(25, "both")[cols].to_string(index=False, formatters=fmt, na_rep="-"))
print(f"\n== richest vs own history (>=3 methods): top 15")
print(df[df.n >= 3].nsmallest(15, "upside")[cols].to_string(index=False, formatters=fmt, na_rep="-"))
out = "/app/.data/fair_value_scan.csv"
_tmp = str(out) + ".tmp"
df.sort_values("upside", ascending=False).to_csv(_tmp, index=False)
os.replace(_tmp, out)
print(f"\nall {len(df)} -> {out}")
