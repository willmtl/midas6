"""News-day gaps across all US stocks: a gap of 20%+ at the open on heavy volume is the price mark of news (earnings,
FDA, deals, offerings). Does fading or following it pay? Data = Polygon grouped daily (every ticker that traded that
day, delisted ones included, unadjusted), 2017+; ticker-days within 10 calendar days of a split are dropped (Polygon
reference splits). Universe per day: price >= $1 at the prior close, 20-session median dollar volume >= $1M, tickers of
letters only (no units/warrants/rights suffix check beyond that). Events: |open / prior close - 1| >= GAP. Outcomes (gross): open->close (day 0),
open->close of day 5, and close->next close only when day volume >= 3x the 20-session median (known at the close).
  deck-stack exec backend -- python -m engine.experiments.gap_news"""
import os
import concurrent.futures as cf, datetime as dt, re
import numpy as np
import pandas as pd
from engine import data

GAP, RVOL = 0.20, 3.0


def day(d):
    """Grouped daily bars for one date (empty frame on holidays), cached."""
    def build():
        rows = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{d}", adjusted="false")
        return pd.DataFrame([(r["T"], r["o"], r["h"], r["l"], r["c"], r["v"]) for r in rows],
                            columns=["ticker", "open", "high", "low", "close", "volume"])
    return data._cached(f"grouped/{d}", build).assign(date=pd.Timestamp(d))


def splits():
    def build():
        rows = data._polygon("/v3/reference/splits", **{"execution_date.gte": "2016-01-01", "limit": 1000})
        return pd.DataFrame([(r["ticker"], r["execution_date"]) for r in rows], columns=["ticker", "date"])
    return data._cached("grouped_splits", build).assign(date=lambda x: pd.to_datetime(x.date))


def panel(start="2017-01-01"):
    days = [d.strftime("%Y-%m-%d") for d in pd.bdate_range(start, dt.date.today() - dt.timedelta(days=1))]
    with cf.ThreadPoolExecutor(8) as ex:
        p = pd.concat([x for x in ex.map(day, days) if len(x)])
    p = p[p.ticker.str.fullmatch(r"[A-Z]{1,5}")].sort_values(["ticker", "date"])
    s = splits()
    near = s.merge(p[["ticker", "date"]], on="ticker", suffixes=("_s", ""))
    bad = near[(near.date - near.date_s).abs().dt.days <= 10][["ticker", "date"]].drop_duplicates()
    p = p.merge(bad.assign(bad=1), on=["ticker", "date"], how="left")
    return p[p.bad.isna()].drop(columns="bad")


def events(p):
    g = p.groupby("ticker")
    p["prev"] = g.close.shift()
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["mvol"] = g.volume.transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["gap"] = p.open / p.prev - 1
    p["oc"] = p.close / p.open - 1
    span = lambda k: (g.date.shift(-k) - p.date).dt.days       # a split-dropped hole must not stretch the window
    p["next"] = (g.close.shift(-1) / p.close - 1).where((span(1) <= 4) & (p.volume >= RVOL * p.mvol))
    p["d5"] = (g.close.shift(-5) / p.open - 1).where(span(5) <= 9)
    p["gapdays"] = g.date.diff().dt.days                       # a long hole = halt/relisting, not a gap
    # day volume is only known at the close: it may gate the close entry (next), not the open entries (oc, d5)
    ok = (p.prev >= 1) & (p.dvol >= 1e6) & (p.gapdays <= 4)
    return p[ok & (p.gap.abs() >= GAP)].copy()


def summary(e):
    rows = []
    for name, m in (("gap up >= 20%", e.gap >= GAP), ("gap up >= 50%", e.gap >= .5), ("gap up 20-50%, price >= $5", (e.gap.between(GAP, .5)) & (e.prev >= 5)),
                    ("gap down <= -20%", e.gap <= -GAP), ("gap down, price >= $5", (e.gap <= -GAP) & (e.prev >= 5))):
        x = e[m]
        rows.append(dict(group=name, n=len(x), tickers=x.ticker.nunique(), oc=x.oc.mean(), oc_med=x.oc.median(),
                         oc_win=(x.oc > 0).mean(), next=x.next.mean(), d5=x.d5.mean(), d5_med=x.d5.median()))
    return pd.DataFrame(rows).set_index("group")


def main():
    e = events(panel())
    _dst = data.ROOT / "gap_events.parquet"
    _tmp = str(_dst) + ".tmp"
    e.to_parquet(_tmp)
    os.replace(_tmp, _dst)
    print(f"{len(e)} gap events, {e.ticker.nunique()} tickers, {e.date.min().date()} to {e.date.max().date()}")
    print(summary(e).to_string(float_format=lambda v: f"{v:+.2%}" if abs(v) < 10 else f"{v:.0f}"))
    print("\nby year, gap up >= 20%: open->close mean / median, n")
    u = e[e.gap >= GAP]
    print(u.groupby(u.date.dt.year).oc.agg(["mean", "median", "size"]).to_string(float_format=lambda v: f"{v:+.2%}" if abs(v) < 10 else f"{v:.0f}"))


if __name__ == "__main__":
    main()
