"""Senators' stock trades (STOCK Act periodic transaction reports, senate-stock-watcher-data aggregate JSON, 2012-06 to
2020-12; Ziobrowski 2004 / Eggers-Hainmueller 2013). No disclosure date in the file: known = trade date + 45 days (the
legal deadline; late filers make this slightly optimistic for a few). Purchases long, sales short; one event per ticker
per 30 days; next-open entry, insider_cluster K=10 book and costs. Cells (side x hold 5/21/63) ranked on 2016-2018 (Polygon prices start 2016)
Sharpe, 2019-2021Q1 is the check.
  deck-stack exec backend -- python -m engine.experiments.congress"""
import json, urllib.request
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments import insider_cluster as ic
from engine.experiments.gap_news import panel

URL = "https://raw.githubusercontent.com/timothycarambat/senate-stock-watcher-data/master/aggregate/all_transactions.json"


def main():
    d = data._cached("congress/senate", lambda: pd.DataFrame(json.load(urllib.request.urlopen(URL, timeout=120))))
    d = d[(d.asset_type == "Stock") & d.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    d["filed"] = pd.to_datetime(d.transaction_date, errors="coerce") + pd.Timedelta(days=45)
    p = panel()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    spy = cl["SPY"].pct_change().fillna(0)
    rows = []
    for side, kind in ((1, "Purchase"), (-1, "Sale")):
        e = d[d.type.str.startswith(kind) & d.ticker.isin(cl.columns)].dropna(subset=["filed"]).sort_values("filed")
        e = e[e.groupby("ticker").filed.diff().dt.days.fillna(999) > 30][["ticker", "filed"]]
        e["i"] = sess.searchsorted(e.filed, side="right")
        e = e[e.i < len(sess)]
        e["d_in"] = sess[e.i]
        ic.COST = abs(ic.COST) * side
        for hold in (5, 21, 63):
            r = side * ic.book(e, hold, sess, cl, op)
            a_, b_ = stats((1 + r["2016-01-01":"2018-12-31"]).cumprod()), stats((1 + r["2018-12-31":"2021-03-31"]).cumprod())
            rows.append(dict(side=side, hold=hold, n=len(e), is_cagr=a_["cagr"], is_sh=a_["sharpe"], oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    print(pd.DataFrame(rows).sort_values("is_sh", ascending=False).to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    for nm, sl in (("2016-2018", slice("2016", "2018")), ("2019-2021Q1", slice("2018-12-31", "2021-03-31"))):
        m = stats((1 + spy[sl]).cumprod())
        print(f"SPY {nm}: CAGR {m['cagr']:+.1%} Sharpe {m['sharpe']:.2f}")


if __name__ == "__main__":
    main()
