"""Overnight news sentiment per stock (Polygon news, 2021-06+, with its per-ticker `insights` sentiment). For each
ticker and session: articles published between the prior session's 16:00 and 09:25 ET naming the ticker; net = #positive
- #negative insights. Universe: prior close >= $5, 20-session median dollar volume >= $10M (Polygon grouped daily).
Trade the open in the direction of net (long > 0, short < 0), exit at the close (day 0) or hold to the next close
(day 1), COST per side; equal weight across the day's signals, at most K a day (largest |net| first, then most articles).
  deck-stack exec backend -- python -m engine.experiments.news_sent"""
import concurrent.futures as cf
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.gap_news import panel

COST, K = 0.001, 10


def month(m):
    a = pd.Period(m, "M")
    def build():
        rows = data._polygon("/v2/reference/news", limit=1000, order="asc", sort="published_utc",
                             **{"published_utc.gte": str(a.start_time.date()), "published_utc.lt": str((a + 1).start_time.date())})
        out = []
        for r in rows:
            sent = {i.get("ticker"): i.get("sentiment") for i in r.get("insights") or []}
            out += [(r["published_utc"], tk, sent.get(tk), r.get("publisher", {}).get("name"), r["title"]) for tk in r.get("tickers") or []]
        return pd.DataFrame(out, columns=["t", "ticker", "sent", "pub", "title"])
    return data._cached(f"news_tk_{m}", build)


def main():
    months = [str(p) for p in pd.period_range("2021-06", pd.Timestamp.today().to_period("M") - 1, freq="M")]
    with cf.ThreadPoolExecutor(4) as ex:
        n = pd.concat(list(ex.map(month, months)), ignore_index=True)
    n = n[n.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    print(f"{len(n)} article-tickers, sentiment present {n.sent.notna().mean():.0%}; by year:",
          n.assign(y=n.t.str[:4]).groupby("y").sent.apply(lambda s: f"{len(s)}/{s.notna().mean():.0%}").to_dict())
    t = pd.to_datetime(n.t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    p = panel("2021-05-01")
    g = p.groupby("ticker")
    p["prev"] = g.close.shift()
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["d0"] = p.close / p.open - 1
    p["d1"] = (g.close.shift(-1) / p.open - 1).where((g.date.shift(-1) - p.date).dt.days <= 4)   # not across a split hole
    p["gapdays"] = g.date.diff().dt.days
    p = p[(p.prev >= 5) & (p.dvol >= 1e7) & (p.gapdays <= 4)]
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    # session an article feeds: the first session whose 09:25 is after the article and whose prior 16:00 is before it
    i = sess.searchsorted(t - pd.Timedelta(hours=9, minutes=25), side="left")
    ok = (i < len(sess)) & (t >= np.where(i > 0, sess[np.maximum(i - 1, 0)] + pd.Timedelta(hours=16), pd.Timestamp(0)))
    n = n[ok].assign(date=sess[i[ok]])
    s = n.assign(pos=n.sent.eq("positive"), neg=n.sent.eq("negative")).groupby(["date", "ticker"]).agg(
        pos=("pos", "sum"), neg=("neg", "sum"), arts=("title", "size")).reset_index()
    s["net"] = s.pos - s.neg
    s = s[s.net != 0].merge(p[["date", "ticker", "d0", "d1"]], on=["date", "ticker"])
    s["side"] = np.sign(s.net)
    for h in ("d0", "d1"):
        s[h + "n"] = s.side * s[h] - 2 * COST
    print(f"{len(s)} signals; mean net per trade day0 {s.d0n.mean():+.3%} day1 {s.d1n.mean():+.3%}")
    print(s.groupby([s.date.dt.year, "side"])[["d0n", "d1n"]].agg(["mean", "size"]).round(4).to_string())
    top = s.assign(a=s.net.abs()).sort_values(["a", "arts"], ascending=False).groupby("date").head(K)
    for h in ("d0n", "d1n"):
        r = top.groupby("date")[h].sum().div(K).reindex(sess[sess >= top.date.min()]).fillna(0)   # from the first news session
        if h == "d1n":                                   # two-day holds overlap: half the capital each
            r = (r + r.shift().fillna(0)) / 4             # each day earns ~half the 2-day return on half the capital
        e = (1 + r).cumprod()
        e = pd.concat([pd.Series([1.0], [e.index[0] - pd.Timedelta(days=1)]), e])   # base before the first session
        for name, sl in (("all", slice(None)), ("2021-2023", slice(None, "2023-12-31")), ("2024+", slice("2024-01-01", None))):
            w = e[sl]
            st = stats(pd.concat([e[e.index < w.index[0]].iloc[-1:], w]))   # window from the prior close
            print(f"{h} top {K} {name:10} CAGR {st['cagr']:+.1%} Sharpe {st['sharpe']:.2f} DD {st['max_dd']:+.1%}")


if __name__ == "__main__":
    main()
