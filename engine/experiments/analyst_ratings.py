"""Analyst rating news (Benzinga ratings via Polygon, 2011+; Womack 1996 post-recommendation drift). Event known at its
timestamp: before 09:30 ET trades that session's open, otherwise the next session's open. Types: upgrade / initiation
at a buy rating (long), downgrade (short), price-target raise / cut >= 20% (long / short); one per ticker per 30 days;
price >= $3, 20-session median dollar volume >= $1M; insider_cluster K=10 book and costs. Cells (type x size all/small
<$10M x hold 5/21/63) ranked on 2017-2020 Sharpe (panel starts 2017), 2021+ is the check.
  deck-stack exec backend -- python -m engine.experiments.analyst_ratings"""
import concurrent.futures as cf
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments import insider_cluster as ic
from engine.experiments.gap_news import panel

BUY = {"buy", "strong buy", "outperform", "overweight", "market outperform", "sector outperform", "accumulate", "positive", "add"}


def month(m):
    a = pd.Period(m, "M")
    cols = ["date", "time", "ticker", "rating_action", "rating", "price_target", "previous_price_target", "firm"]
    return data._cached(f"benzinga/ratings_{m}", lambda: pd.DataFrame(
        data._polygon("/benzinga/v1/ratings", limit=1000, **{"date.gte": str(a.start_time.date()), "date.lt": str((a + 1).start_time.date())}),
        columns=cols)[cols])


def eq(x):   # base 1.0 the day before the window: stats() measures from the first level, keep day one
    return pd.concat([pd.Series(1.0, [x.index[0] - pd.Timedelta(days=1)]), (1 + x).cumprod()])


def main():
    months = [str(p) for p in pd.period_range("2015-10", pd.Timestamp.today().to_period("M") - 1, freq="M")]
    with cf.ThreadPoolExecutor(4) as ex:
        b = pd.concat(list(ex.map(month, months)), ignore_index=True)
    b = b[b.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    print(len(b), "ratings;", b.rating_action.value_counts().head(8).to_dict())
    pt = pd.to_numeric(b.price_target, errors="coerce") / pd.to_numeric(b.previous_price_target, errors="coerce")
    typ = {"upgrade": (b.rating_action == "upgrades", 1), "init_buy": (b.rating_action.str.startswith("initiates") & b.rating.str.lower().isin(BUY), 1),
           "downgrade": (b.rating_action == "downgrades", -1), "pt_up20": (pt >= 1.2, 1), "pt_cut20": (pt <= 1 / 1.2, -1)}
    b["filed"] = pd.to_datetime(b.date) - pd.to_timedelta((b.time.fillna("23:59") < "09:30").astype(int), unit="D")   # pre-open: that day's open
    p = panel()
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = p.groupby("ticker").close.shift()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    px = p.set_index(["ticker", "date"])
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    rows = []
    for name, (mask, side) in typ.items():
        e = b[mask & b.ticker.isin(cl.columns)].sort_values("filed")
        e = e[e.groupby("ticker").filed.diff().dt.days.fillna(999) > 30][["ticker", "filed"]].copy()
        e["i"] = sess.searchsorted(e.filed, side="right")
        e = e[e.i < len(sess)]
        e["d_in"] = sess[e.i]
        k = pd.MultiIndex.from_arrays([e.ticker, e.d_in])
        e["prev"], e["dvol"] = (px[c].reindex(k).values for c in ("prev", "dvol"))
        e = e[(e.prev >= 3) & (e.dvol >= 1e6)]
        ic.COST = abs(ic.COST) * side
        for size, hi in (("all", np.inf), ("small", 1e7)):
            y = e[e.dvol <= hi]
            for hold in (5, 21, 63):
                r = side * ic.book(y, hold, sess, cl, op)
                a_, b_ = stats(eq(r["2016-01-01":"2020-12-31"])), stats(eq(r["2021-01-01":]))
                rows.append(dict(type=name, size=size, hold=hold, n=len(y), is_cagr=a_["cagr"], is_sh=a_["sharpe"], oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    pd.set_option("display.width", 200)
    print(pd.DataFrame(rows).sort_values("is_sh", ascending=False).to_string(index=False, float_format=lambda v: f"{v:+.2f}"))


if __name__ == "__main__":
    main()
