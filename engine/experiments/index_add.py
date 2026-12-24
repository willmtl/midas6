"""S&P 500 adds and drops on the effective (join) date, from Wikipedia's "Selected changes" table (revision 1355685534,
2026-06). The announcement is usually ~5 sessions before the effective date and is not in the table, so entry -2 sessions
(the run-up into the index rebalance) assumes it was public by then; entry +1 = the open after joining. Grid: added vs
removed x long/short x entry -2/+1 x hold 2/5/21/63 sessions, ranked on 2017-2020 Sharpe; 2021+ is the check. Same
K-slot book and costs as insider_cluster (no borrow fee on shorts).
  deck-stack exec backend -- python -m engine.experiments.index_add"""
import io, urllib.request
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments import insider_cluster as ic
from engine.experiments.gap_news import panel


def changes():
    def build():
        h = urllib.request.urlopen(urllib.request.Request("https://en.wikipedia.org/w/index.php?oldid=1355685534",
                                                          headers={"User-Agent": "research bot"}), timeout=60).read().decode()
        t = pd.read_html(io.StringIO(h))[1]
        t.columns = ["date", "added", "added_name", "removed", "removed_name", "reason"]
        return t
    return data._cached("wiki/sp500_changes", build)


def main():
    t = changes()
    t["date"] = pd.to_datetime(t.date, errors="coerce")
    p = panel()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    rows = []
    for grp in ("added", "removed"):
        e = t.dropna(subset=["date", grp]).rename(columns={grp: "ticker", "date": "filed"})[["ticker", "filed"]]
        e = e[e.ticker.isin(cl.columns) & (e.filed >= "2016-06-01")]
        base = sess.searchsorted(e.filed)                     # effective session
        for off in (-2, 1):
            x = e.assign(i=base + off)
            x = x[(x.i >= 0) & (x.i < len(sess))]
            x["d_in"] = sess[x.i]
            for side in (1, -1):
                ic.COST = abs(ic.COST) * side
                for hold in (2, 5, 21, 63):
                    r = side * ic.book(x, hold, sess, cl, op)
                    a_, b_ = stats((1 + r[:"2020-12-31"]).cumprod()), stats((1 + r["2020-12-31":]).cumprod())   # OOS from the 2020 year-end close
                    rows.append(dict(grp=grp, off=off, side=side, hold=hold, n=len(x), is_cagr=a_["cagr"], is_sh=a_["sharpe"],
                                     oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    print(pd.DataFrame(rows).sort_values("is_sh", ascending=False).head(12).to_string(index=False, float_format=lambda v: f"{v:+.2f}"))


if __name__ == "__main__":
    main()
