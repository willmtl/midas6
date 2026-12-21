"""Spin-offs (Cusatis-Miles-Woolridge 1993, Greenblatt): the spun-off company tends to drift up in its first months
as index funds and parents' holders dump it. Event: an initial Form 10-12B filing (EDGAR full-index); its CIK -> ticker
via Form 345 issuer records (nearest within 365 days); the first session that ticker trades in the Polygon panel within
365 days after the filing is day 0. Buy at the open of day 0 + DELAY (prior close >= $3, 20-session median dollar
volume >= $1M), K-slot book and costs as insider_cluster. 6 cells (delay 2/21 x hold 63/126/252) ranked on 2017-2020
Sharpe; 2021+ is the check.
  deck-stack exec backend -- python -m engine.experiments.spinoff"""
import numpy as np
import pandas as pd
from engine.metrics import stats
from engine.experiments.gap_news import panel
from engine.experiments.insider_cluster import book
from engine.experiments.activist_13d import QS, filings13d, issuers


def main():
    f = pd.concat([filings13d(q, "10-12B") for q in QS]).drop_duplicates("cik")
    f["cik"] = f.cik.astype(int).astype(str)
    f["filed"] = pd.to_datetime(f.filed)
    iss = pd.concat([issuers(q) for q in QS])
    iss["cik"] = iss.cik.astype(int).astype(str)
    iss["filed"] = pd.to_datetime(iss.filed)
    iss = iss[iss.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)].sort_values("filed")
    e = pd.merge_asof(f.sort_values("filed"), iss.rename(columns={"filed": "seen"}), left_on="filed", right_on="seen",
                      by="cik", direction="forward", tolerance=pd.Timedelta(days=365)).dropna(subset=["ticker"])
    p = panel()
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = p.groupby("ticker").close.shift()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    px = p.set_index(["ticker", "date"])
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    spy = cl["SPY"].pct_change().fillna(0)
    first = p.groupby("ticker").date.min()
    e["d0"] = e.ticker.map(first)
    # a ticker already trading before the filing is not a new spin-off (or was reused): skip
    e = e[(e.d0 > e.filed) & (e.d0 <= e.filed + pd.Timedelta(days=365))].drop_duplicates("ticker")
    print(f"{len(f)} initial 10-12B filings, {len(e)} new listings matched")
    rows = []
    for delay in (2, 21):
        x = e.copy()
        x["i"] = sess.searchsorted(x.d0) + delay
        x = x[x.i < len(sess)]
        x["d_in"] = sess[x.i]
        x["filed"] = x.d_in
        k = pd.MultiIndex.from_arrays([x.ticker, x.d_in])
        x["open"], x["prev"], x["dvol"] = (px[c].reindex(k).values for c in ("open", "prev", "dvol"))
        x = x[(x.prev >= 3) & (x.dvol >= 1e6)].dropna(subset=["open"])
        for hold in (63, 126, 252):
            r = book(x, hold, sess, cl, op)
            eq = (1 + r).cumprod()   # 2021+ from the 2020 year-end close: stats() measures from the first level
            a_, b_ = stats(eq[:"2020-12-31"]), stats(eq["2020-12-31":])
            rows.append(dict(delay=delay, hold=hold, n=len(x), is_cagr=a_["cagr"], is_sh=a_["sharpe"],
                             oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    t = pd.DataFrame(rows).sort_values("is_sh", ascending=False)
    print(t.to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    m = stats((1 + spy).cumprod()["2020-12-31":])
    print(f"SPY 2021+: CAGR {m['cagr']:+.1%} Sharpe {m['sharpe']:.2f}")


if __name__ == "__main__":
    main()
