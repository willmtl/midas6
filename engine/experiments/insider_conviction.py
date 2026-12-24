"""Insider conviction buys (Form 4): one insider's open-market purchase (code P, $100k+) that is a big share of what they
hold afterwards: ratio = shares bought / shares owned after the trade >= R (0.5 = at least doubled the stake). One event
per ticker per 90 days, entry at the open of the first session after the filing date; same price/volume filters, K-slot
book and costs as insider_cluster. 12-cell grid (R 0.2/0.5/0.8 x all vs small $1-10M dollar volume x hold 21/63) fixed
before looking, ranked on 2017-2020 Sharpe only; 2021+ is the check.
  deck-stack exec backend -- python -m engine.experiments.insider_conviction"""
import numpy as np
import pandas as pd
from engine.metrics import stats
from engine.experiments.gap_news import panel
from engine.experiments.income_etfs import total_return
from engine.experiments.insider_cluster import MINVAL, book, quarter


def main():
    qs = [f"{y}q{q}" for y in range(2016, 2027) for q in range(1, 5)][3:]
    b = pd.concat([quarter(q) for q in qs])
    b = b[(b.value >= MINVAL) & b.filed.notna() & (b.owned > 0) & b.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    b["ratio"] = b.shares / b.owned
    p = panel()
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = p.groupby("ticker").close.shift()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    px = p.set_index(["ticker", "date"])
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    spy = total_return("SPY", "2016-01-01")[0].reindex(sess).ffill().pct_change().fillna(0)   # panel close is price-only
    rows = []
    for R in (0.2, 0.5, 0.8):
        x = b[b.ratio >= R].sort_values("filed")
        keep, last = [], {}
        for tk, d in zip(x.ticker, x.filed):
            ok = tk not in last or (d - last[tk]).days > 90
            keep.append(ok)
            last[tk] = d if ok else last[tk]
        e = x[keep][["ticker", "filed"]].copy()
        e["i"] = sess.searchsorted(e.filed, side="right")
        e = e[e.i < len(sess)]
        e["d_in"] = sess[e.i]
        k = pd.MultiIndex.from_arrays([e.ticker, e.d_in])
        e["open"], e["prev"], e["dvol"] = (px[c].reindex(k).values for c in ("open", "prev", "dvol"))
        e = e[(e.prev >= 3) & (e.dvol >= 1e6)].dropna(subset=["open"])
        for size, hi in (("all", np.inf), ("small", 1e7)):
            y = e[e.dvol <= hi]
            for hold in (21, 63):
                r = book(y, hold, sess, cl, op)
                ri = r[:"2020-12-31"]   # from the session before each slice: stats() drops the first level's return
                a_, b_ = stats((1 + ri.iloc[max(ri.ne(0).values.argmax() - 1, 0):]).cumprod()), stats((1 + r.iloc[len(ri) - 1:]).cumprod())
                rows.append(dict(R=R, size=size, hold=hold, n=len(y), is_cagr=a_["cagr"], is_sh=a_["sharpe"],
                                 oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    t = pd.DataFrame(rows).sort_values("is_sh", ascending=False)
    print(t.to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    m = stats((1 + spy.iloc[len(spy[:"2020-12-31"]) - 1:]).cumprod())
    print(f"SPY 2021+: CAGR {m['cagr']:+.1%} Sharpe {m['sharpe']:.2f}; IS-best cell OOS: {t.iloc[0][['oos_cagr', 'oos_sh', 'oos_dd']].to_dict()}")


if __name__ == "__main__":
    main()
