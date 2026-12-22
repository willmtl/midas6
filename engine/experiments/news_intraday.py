"""Intraday news timing (Polygon news + insights sentiment, 2021-06+). Pre-registered: articles naming exactly one
ticker, published 09:45-15:00 ET on a session day, sentiment positive/negative; prior close >= $5, 20-session median
dollar volume >= $10M. Entry at the open of the first 5-minute bar starting >= publish + 5 min, exit at the day's last
5-minute close; COST per side. Each day the first K signals by publish time (one per ticker), 1/K equity each.
Two directions (follow sentiment / fade it), ranked on 2021-06..2023; 2024+ is the check.
  deck-stack exec backend -- python -m engine.experiments.news_intraday"""
import concurrent.futures as cf
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.gap_news import panel
from engine.experiments.news_sent import month

COST, K = 0.001, 5


def trade(x):
    try:
        b = data.bars_5m(x.ticker, x.date.strftime("%Y-%m-%d"))
    except Exception:
        return None
    b = b[b.index.tz_localize(None) >= x.t + pd.Timedelta(minutes=5)]
    return None if len(b) < 2 else b.close.iloc[-1] / b.open.iloc[0] - 1


def main():
    months = [str(p) for p in pd.period_range("2021-06", pd.Timestamp.today().to_period("M") - 1, freq="M")]
    with cf.ThreadPoolExecutor(4) as ex:
        n = pd.concat(list(ex.map(month, months)), ignore_index=True)
    one = n.groupby(["t", "title"]).ticker.transform("size") == 1
    n = n[one & n.sent.isin(["positive", "negative"]) & n.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    n["t"] = pd.to_datetime(n.t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    n = n[n.t.dt.strftime("%H:%M").between("09:45", "15:00")]
    n["date"] = n.t.dt.normalize()
    p = panel("2021-05-01")
    p["prev"] = p.groupby("ticker").close.shift()
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    n = n.merge(p[(p.prev >= 5) & (p.dvol >= 1e7)][["date", "ticker"]], on=["date", "ticker"])
    n = n.sort_values("t").drop_duplicates(["date", "ticker"]).groupby("date").head(K)
    print(f"{len(n)} signals on {n.date.nunique()} days, positive {n.sent.eq('positive').mean():.0%}")
    with cf.ThreadPoolExecutor(8) as ex:
        n["ret"] = list(ex.map(trade, n.itertuples()))
    n = n.dropna(subset=["ret"])
    sess = pd.DatetimeIndex(sorted(p[p.date >= "2021-06-01"].date.unique()))
    sd = n.sent.map({"positive": 1, "negative": -1})
    for name, side in (("follow", sd), ("fade", -sd)):
        n["net"] = side * n.ret - 2 * COST
        r = n.groupby("date").net.sum().div(K).reindex(sess).fillna(0)
        print(name, "mean/trade", f"{n.net.mean():+.3%}", n.groupby([n.date.dt.year, n.sent]).net.mean().round(4).to_dict())
        for nm, sl in (("2021-06..2023", slice(None, "2023-12-31")), ("2024+", slice("2024-01-01", None))):
            s = stats(pd.concat([pd.Series([1.0], [r[sl].index[0] - pd.Timedelta(days=1)]), (1 + r[sl]).cumprod()]))   # base before the first session
            print(f"  {nm:14} CAGR {s['cagr']:+.1%} Sharpe {s['sharpe']:.2f} DD {s['max_dd']:+.1%}")


if __name__ == "__main__":
    main()
